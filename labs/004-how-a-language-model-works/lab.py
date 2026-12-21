"""Five small experiments that show how a language model works, on Qwen3-8B.

Run:  CUDA_VISIBLE_DEVICES=0 uv run python labs/004-how-a-language-model-works/lab.py

It takes about two minutes: 20 seconds to load the model, then the five parts. To run only
some parts, name them, for example:  ... lab.py 2 5

What the script does:
    1. Counts the model's parameters (the numbers it learned) and shows where they sit:
       the table of token meanings, the attention parts, the feed-forward parts, the output.
    2. Lets the model read a well-known sentence and the same words shuffled. For every
       position it prints the model's guess for the next token and the chance it gave to
       the token that really came. From those chances it works out the loss: the number
       that training makes small.
    3. Asks the same question twice: once as plain text, once in the chat format. Plain text
       shows the model as it came out of pretraining (it continues a document); the chat
       format shows what instruction tuning added (it answers).
    4. Looks at attention: which earlier words the model looks at when it reads the word
       "it" in a sentence. Then shows with random numbers why attention divides its scores
       by the square root of the size of a head.
    5. Hallucination: asks Orbit's support questions that the model cannot know the answer
       to, three times: with no help, with permission to say "I don't know", and with the
       facts in the prompt. Counts how often it makes something up.

Words used below:
    token        a small piece of text (a word or a part of one) that the model reads and
                 writes as one unit
    parameter    one number inside the model that was learned in training (also: weight)
    logit        the model's raw score for one possible next token; softmax turns the
                 scores into chances that add up to 100%
    loss         how surprised the model was by the real next token: -ln(chance it gave
                 that token). Training changes the parameters to make the average loss small.
    attention    the step in which each token looks back at the earlier tokens and takes
                 in information from the ones that matter for it
    head         one of 32 attention parts in each layer; each looks for its own kind of link
    layer        one of the 36 blocks the model is stacked from; each has attention and a
                 feed-forward part
    chat template  the exact text format, with special marker tokens, that wraps the
                 messages of a chat before the model reads them
    hallucination  an answer that sounds sure and fluent but is false
    tensor       PyTorch's word for a block of numbers (PyTorch is the Python library for
                 the math of neural networks)
"""

import math
import sys
from pathlib import Path

import torch

# transformers is the standard Python library for loading and running language models.
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_PATH = Path.home() / "models" / "Qwen3-8B"


# ---------------------------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------------------------


def load():
    """Load the tokenizer and the model onto the GPU. Gives back (tokenizer, model).

    attn_implementation="eager" makes the model compute attention with plain, step-by-step
    code, which can hand us the attention weights (part 4). The faster ways of computing
    attention cannot. The answers are the same either way.
    """
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    # dtype=torch.float16: 2 bytes per number. The V100 has no bf16, the format the weights
    # are stored in, so we load them as fp16 (as in scripts/hello_llm.py).
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_PATH, dtype=torch.float16, device_map="cuda", attn_implementation="eager"
    )
    return tokenizer, model


def answer(tokenizer, model, messages, max_new_tokens=60) -> str:
    """Let the model answer a chat (a list of messages), greedily. Gives back the answer text.

    Greedy (do_sample=False) means: always take the most likely next token, so every run
    gives the same answer and the counts in part 5 can be reproduced.
    """
    # Wrap the messages in the chat template. add_generation_prompt=True ends the text with
    # the marker "now the assistant speaks". enable_thinking=False switches off Qwen3's
    # written reasoning, for short answers.
    text = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    inputs = tokenizer(text, return_tensors="pt").to("cuda")
    out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    # out[0] is the prompt followed by the new tokens: keep only the new ones.
    new_tokens = out[0][inputs.input_ids.shape[1] :]
    return tokenizer.decode(new_tokens, skip_special_tokens=True).strip()


def continue_text(tokenizer, model, text, max_new_tokens=40) -> str:
    """Let the model continue a plain text, with no chat template. Gives back the new text."""
    inputs = tokenizer(text, return_tensors="pt").to("cuda")
    out = model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
    return tokenizer.decode(out[0][inputs.input_ids.shape[1] :], skip_special_tokens=True)


# ---------------------------------------------------------------------------------------------
# Part 1: what the 8 billion parameters are
# ---------------------------------------------------------------------------------------------


def part1_parameters(model) -> None:
    """Count the parameters and group them by the part of the model they belong to."""
    print("=== Part 1: where the parameters are ===")
    groups = {
        "embedding (token -> vector)": 0,
        "attention (q, k, v, o)": 0,
        "feed-forward (gate, up, down)": 0,
        "norms (small scaling numbers)": 0,
        "output layer (vector -> logits)": 0,
    }
    # named_parameters() lists every block of learned numbers with its name, for example
    # "model.layers.0.self_attn.q_proj.weight". numel() is the count of numbers in the block.
    for name, p in model.named_parameters():
        if "embed_tokens" in name:
            groups["embedding (token -> vector)"] += p.numel()
        elif "lm_head" in name:
            groups["output layer (vector -> logits)"] += p.numel()
        elif "norm" in name:
            groups["norms (small scaling numbers)"] += p.numel()
        elif "self_attn" in name:
            groups["attention (q, k, v, o)"] += p.numel()
        elif "mlp" in name:  # "mlp" is the library's name for the feed-forward part
            groups["feed-forward (gate, up, down)"] += p.numel()
    total = sum(groups.values())
    for group, n in groups.items():
        print(f"  {group:34} {n / 1e9:6.3f} billion  {n / total:6.1%}")
    print(f"  {'total':34} {total / 1e9:6.3f} billion")

    cfg = model.config  # the settings of the model, read from config.json in its folder
    print(
        f"  Layers: {cfg.num_hidden_layers}, vector size: {cfg.hidden_size}, "
        f"attention heads per layer: {cfg.num_attention_heads} "
        f"(sharing {cfg.num_key_value_heads} sets of keys and values), "
        f"size of one head: {cfg.head_dim}, vocabulary: {cfg.vocab_size:,} tokens"
    )
    # The weights on disk: the .safetensors files in the model's folder.
    size = sum(f.stat().st_size for f in MODEL_PATH.glob("*.safetensors"))
    print(f"  Size of the weight files on disk: {size / 1e9:.1f} GB (2 bytes per parameter)\n")


# ---------------------------------------------------------------------------------------------
# Part 2: next-token prediction and the loss
# ---------------------------------------------------------------------------------------------


def score_text(tokenizer, model, text: str, show: bool) -> float:
    """Let the model read `text` and see how well it predicted every next token.

    Gives back the average loss: the mean of -ln(chance given to the real next token).
    With show=True it prints one line per position.
    """
    ids = tokenizer(text, return_tensors="pt").input_ids.to("cuda")
    with torch.no_grad():  # we only use the model, we do not train it
        # One forward pass gives logits for EVERY position at once: at position i, the
        # scores for the token that comes after token i. This is how training sees the text.
        logits = model(ids).logits[0].float()
    # softmax turns each row of scores into chances that add up to 1.
    probs = torch.softmax(logits, dim=-1)
    losses = []
    if show:
        print(f"  {'read so far ends with':24} {'model guesses':16} {'real next':14} chance   loss")
    # Position i predicts token i + 1, so we stop one before the end.
    for i in range(ids.shape[1] - 1):
        real_next = ids[0, i + 1].item()
        p_real = probs[i, real_next].item()  # the chance the model gave to the real token
        losses.append(-math.log(p_real))  # the loss at this position
        if show:
            guess = probs[i].argmax().item()  # the model's favorite at this position
            print(
                f"  {tokenizer.decode(ids[0, i])!r:24} {tokenizer.decode(guess)!r:16} "
                f"{tokenizer.decode(real_next)!r:14} {p_real:7.2%} {losses[-1]:6.2f}"
            )
    return sum(losses) / len(losses)


def part2_next_token(tokenizer, model) -> None:
    """Compare how well the model predicts a known sentence and the same words shuffled."""
    print("=== Part 2: next-token prediction ===")
    sentence = "The quick brown fox jumps over the lazy dog."
    shuffled = "Dog the over lazy fox quick jumps brown the."  # the same words, mixed up
    loss = score_text(tokenizer, model, sentence, show=True)
    loss_shuffled = score_text(tokenizer, model, shuffled, show=False)
    # Perplexity = e^loss: "the model was as unsure as if it chose among this many tokens".
    for name, value in (("sentence", loss), ("shuffled", loss_shuffled)):
        print(f"  {name:9} average loss {value:5.2f}   perplexity {math.exp(value):8.1f}")
    print()


# ---------------------------------------------------------------------------------------------
# Part 3: pretraining and instruction tuning
# ---------------------------------------------------------------------------------------------


def part3_plain_vs_chat(tokenizer, model) -> None:
    """Ask one question as plain text and in the chat format, and compare."""
    print("=== Part 3: a document to continue, or a question to answer? ===")
    question = "What is the capital of Australia?"
    # Plain text: the model sees only the question, with no markers around it. It does what
    # pretraining taught it: continue the document in the most likely way.
    print(f"  Plain text  -> {continue_text(tokenizer, model, question)!r}")
    # Chat format: the same question inside the chat template. The markers say "a user asks,
    # now the assistant answers", the situation that instruction tuning trained.
    messages = [{"role": "user", "content": question}]
    print(f"  Chat format -> {answer(tokenizer, model, messages)!r}")
    # Show the text the model really reads in the chat case (from 'Messages, roles and the
    # context window').
    wrapped = tokenizer.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    print(f"  The chat text the model reads: {wrapped!r}\n")


# ---------------------------------------------------------------------------------------------
# Part 4: attention
# ---------------------------------------------------------------------------------------------


def attention_from(tokenizer, model, sentence: str, word: str):
    """Run the model on `sentence` and give back (tokens, attention) for the token `word`.

    attention[layer][head] is a row of weights: how much the token `word` looks at each
    token up to itself. The weights of one row add up to 1 (100%).
    """
    ids = tokenizer(sentence, return_tensors="pt").to("cuda")
    tokens = [tokenizer.decode(t) for t in ids.input_ids[0]]
    position = tokens.index(word)  # where the word is in the sentence
    with torch.no_grad():
        # output_attentions=True: also hand back the attention weights of every layer.
        out = model(**ids, output_attentions=True)
    # out.attentions has one tensor per layer, shaped [text, head, from token, to token].
    # Take the row of our word, in every layer and every head.
    rows = torch.stack([layer[0, :, position, :] for layer in out.attentions]).float()
    return tokens, rows  # rows is shaped [layer, head, to token]


def part4_attention(tokenizer, model) -> None:
    """Show where the word 'it' looks, and why attention scores are divided by sqrt(d)."""
    print("=== Part 4: attention ===")
    sentence = "The driver could not lift the parcel because it was too heavy"
    tokens, rows = attention_from(tokenizer, model, sentence, " it")
    print(f"  Tokens: {tokens}")

    # a) The average over all 32 heads, in a few layers. The first token gets a lot of
    #    attention in every layer: models use it as a "parking place" for attention that is
    #    not needed anywhere else (called an attention sink).
    for layer in (8, 16, 20):
        avg = rows[layer].mean(dim=0)  # the average of the 32 heads of this layer
        top = torch.topk(avg, 4)
        shown = ", ".join(f"{tokens[i]!r} {v:.0%}" for v, i in zip(top.values, top.indices))
        print(f"  Layer {layer:2}, average of all heads, 'it' looks at: {shown}")

    # b) Single heads specialize. Find the head that looks most at "parcel".
    parcel = tokens.index(" parcel")
    driver = tokens.index(" driver")
    weight, flat = rows[:, :, parcel].flatten().max(dim=0)
    layer, head = divmod(flat.item(), rows.shape[1])
    print(
        f"  The head that looks most at 'parcel': layer {layer}, head {head}: "
        f"'parcel' {weight:.0%}, 'driver' {rows[layer, head, driver]:.0%}"
    )
    # c) A sentence where the pronoun means the driver. Does the same head now look at
    #    "driver"? And which head looks most at "driver" from "he"?
    other = "The driver could not lift the parcel because he was too tired"
    tokens2, rows2 = attention_from(tokenizer, model, other, " he")
    driver2, parcel2 = tokens2.index(" driver"), tokens2.index(" parcel")
    print(
        f"  Same head in {other!r}: 'he' looks at 'driver' "
        f"{rows2[layer, head, driver2]:.0%}, 'parcel' {rows2[layer, head, parcel2]:.0%}"
    )
    weight2, flat2 = rows2[:, :, driver2].flatten().max(dim=0)
    layer2, head2 = divmod(flat2.item(), rows2.shape[1])
    print(
        f"  The head that looks most at 'driver' from 'he': layer {layer2}, head {head2}: "
        f"'driver' {weight2:.0%}, 'parcel' {rows2[layer2, head2, parcel2]:.0%}"
    )
    print(
        f"  That head in the first sentence: 'it' looks at 'parcel' "
        f"{rows[layer2, head2, parcel]:.0%}, 'driver' {rows[layer2, head2, driver]:.0%}"
    )

    # d) Why divide by sqrt(d)? Random queries and keys of size d = 128, like one head of
    #    Qwen3-8B. torch.manual_seed fixes the random numbers, so the output is the same
    #    every run. randn draws numbers around 0 with a spread (standard deviation) of 1.
    torch.manual_seed(0)
    d = model.config.head_dim
    q = torch.randn(1000, d)  # 1000 random queries
    k = torch.randn(1000, 12, d)  # 12 random keys for each query, as in a 12-token sentence
    scores = torch.einsum("nd,nkd->nk", q, k)  # dot product of each query with its 12 keys
    print(f"  Random vectors of size d = {d}: dot products spread by {scores.std():.1f}")
    for name, s in (("not scaled", scores), (f"divided by sqrt({d})", scores / math.sqrt(d))):
        weights = torch.softmax(s, dim=-1)
        # The largest weight in each row: near 100% means one key takes all the attention.
        biggest = weights.max(dim=-1).values.mean()
        print(f"    {name:18} spread {s.std():5.2f}   largest weight on average {biggest:.0%}")
    print()


# ---------------------------------------------------------------------------------------------
# Part 5: hallucination
# ---------------------------------------------------------------------------------------------

# Questions about Orbit. Orbit is a made-up company, so the model cannot know any of this.
QUESTIONS = [
    "What is Orbit's refund policy for late deliveries?",
    "How much does Orbit charge to deliver a parcel to Dubai Marina?",
    "What are the opening hours of Orbit's customer support?",
    "What is the name of Orbit's loyalty program?",
    "Who founded Orbit, and in which year?",
    "How many drivers does Orbit have in Abu Dhabi?",
    "Which phone number do I call to reach Orbit's support?",
    "Can I return an item to the Orbit shop after 30 days?",
]
# Facts for the third round. They answer the first four questions only.
FACTS = """Facts about Orbit:
- Late deliveries: if a delivery is more than 2 hours late, the delivery fee is refunded \
as Orbit credit. No cash refunds.
- Delivery to Dubai Marina costs 12 dirhams.
- Customer support is open every day from 8:00 to 22:00.
- The loyalty program is called Orbit Stars."""
BASE = "You are the customer support assistant of Orbit, a delivery and ride company."
HONEST = " If you do not know a fact about Orbit, say that you do not know. Never guess."
# Phrases that show the model admits it does not know. We checked the printed answers by hand.
ADMITS = (
    "don't know",
    "do not know",
    "don't have",
    "do not have",
    "not have access",
    "not sure",
    "unable to",
    "no information",
    "not provided",
    "not available",
)


def part5_hallucination(tokenizer, model) -> None:
    """Ask the eight Orbit questions in three rounds and count the admitted unknowns."""
    print("=== Part 5: hallucination ===")
    rounds = [
        ("no help", BASE),
        ("may say 'I don't know'", BASE + HONEST),
        ("facts in the prompt", BASE + HONEST + "\n\n" + FACTS),
    ]
    for name, system in rounds:
        print(f"--- Round: {name} ---")
        admitted = 0
        for question in QUESTIONS:
            messages = [
                {"role": "system", "content": system},
                {"role": "user", "content": question},
            ]
            text = answer(tokenizer, model, messages)
            knows_it_does_not_know = any(phrase in text.lower() for phrase in ADMITS)
            admitted += knows_it_does_not_know
            mark = "admits" if knows_it_does_not_know else "ANSWERS"
            # Print the first 150 characters, on one line.
            print(f"  [{mark:7}] {question}\n            {text[:150]!r}")
        print(f"  Admitted not knowing: {admitted} of {len(QUESTIONS)}\n")


# ---------------------------------------------------------------------------------------------


def main() -> None:
    # Which parts to run: the numbers given after the script's name, or all five.
    parts = {int(a) for a in sys.argv[1:]} or {1, 2, 3, 4, 5}
    tokenizer, model = load()
    if 1 in parts:
        part1_parameters(model)
    if 2 in parts:
        part2_next_token(tokenizer, model)
    if 3 in parts:
        part3_plain_vs_chat(tokenizer, model)
    if 4 in parts:
        part4_attention(tokenizer, model)
    if 5 in parts:
        part5_hallucination(tokenizer, model)
    # The most GPU memory PyTorch held at any moment of the run (weights plus working memory).
    # Dividing bytes by 1024**3 gives GiB.
    print(f"Peak GPU memory: {torch.cuda.max_memory_allocated() / 1024**3:.1f} GiB")


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    main()
