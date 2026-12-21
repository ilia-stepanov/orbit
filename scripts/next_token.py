"""Look inside generation: the model only ever predicts a probability for each possible next token.

Run:  CUDA_VISIBLE_DEVICES=0 uv run python scripts/next_token.py

What the script does:
    1. Runs the model once on a prompt and takes its score for every possible next token.
    2. Turns the scores into chances at three temperatures, and prints the favorites.
    3. Lets the model continue the prompt in three ways, three times each, to compare them.

Words used below:
    token        a small piece of text that the model reads and writes as one unit
    vocabulary   the list of all the tokens the model knows (about 150,000)
    prompt       the text we send to the model
    logit        the model's raw score for one token: higher means "more likely to come next"
    softmax      the formula that turns scores into probabilities
    probability  a chance from 0% to 100%; over all tokens the chances add up to 100%
    temperature  a number that the scores are divided by before softmax: low makes the
                 favorite win more clearly, high makes all tokens more equal
    tensor       PyTorch's word for a block of numbers (PyTorch is the Python package for AI math)
"""

from pathlib import Path

import torch

# transformers is the standard Python package for loading and running language models.
from transformers import AutoModelForCausalLM, AutoTokenizer

MODEL_PATH = Path.home() / "models" / "Qwen3-8B"
# The start of a sentence. The model has to continue it. Change it and run the script again.
PROMPT = "The most popular database for analytics is"


def show_top_tokens(probs: torch.Tensor, tokenizer, k: int = 8) -> None:
    """Print the k most likely next tokens, each with its chance and a bar made of '#'.

    probs      one probability for every token in the vocabulary
    tokenizer  needed to turn the number of a token back into text
    k          how many tokens to show
    """
    # topk() finds the k biggest values. It gives back the values and their positions
    # ("indices"). The position of a probability is the ID of its token.
    top = torch.topk(probs, k)
    for p, i in zip(top.values, top.indices):  # p = the chance, i = the token ID
        bar = "#" * int(p * 50)  # a chance of 100% would be a bar of 50 characters
        # !r prints the token in quotes, so that a space at its start can be seen.
        # :16 pads it to 16 characters, and :6.1% prints the chance as a percentage.
        print(f"  {tokenizer.decode([i])!r:16} {p:6.1%} {bar}")


def main() -> None:
    # Load the tokenizer and the model, with fp16 numbers, onto the GPU (as in hello_llm.py).
    tokenizer = AutoTokenizer.from_pretrained(MODEL_PATH)
    model = AutoModelForCausalLM.from_pretrained(MODEL_PATH, dtype=torch.float16, device_map="cuda")
    # Cut the prompt into tokens and copy their numbers to the GPU. There is no chat template
    # here, because we want the model to continue a plain sentence, not to answer a question.
    inputs = tokenizer(PROMPT, return_tensors="pt").to("cuda")

    # 1. One forward pass gives a score (logit) for every token in the vocabulary.
    # A forward pass is one run of the model over the text.
    # torch.no_grad() says "we only use the model, we do not train it", which saves memory.
    with torch.no_grad():
        # .logits has three axes: [text, position, vocabulary]. For every position in the text
        # it holds one score for every token that could come next. [0, -1] takes the first text
        # and the last position. .float() turns the scores from fp16 into fp32, so that the
        # math below is more exact.
        logits = model(**inputs).logits[0, -1].float()  # scores for the token after the prompt
    print(f"Prompt: {PROMPT!r}")
    print(f"The model returns {logits.shape[0]:,} scores, one per vocabulary token.\n")

    # 2. Temperature divides the scores before softmax turns them into probabilities.
    for temperature in (0.2, 1.0, 2.0):
        # Dividing by a number below 1 makes the gaps between the scores bigger, so the favorite
        # wins more clearly. Dividing by a number above 1 makes the gaps smaller.
        # dim=-1 means "along the last axis": here, over all the tokens.
        probs = torch.softmax(logits / temperature, dim=-1)
        print(f"Temperature {temperature}:")
        show_top_tokens(probs, tokenizer)
        print()

    # 3. Generation repeats this step. Compare greedy decoding with sampling.
    # Each setting is a name, and the options that are passed on to generate():
    #   do_sample=False     always take the most likely token (greedy decoding)
    #   do_sample=True      pick at random, weighted by the chances (sampling)
    #   temperature         as in step 2
    #   top_p=0.9           keep only the most likely tokens whose chances add up to 90%
    #   top_p=1.0, top_k=0  switch both filters off, so that every token can be picked
    settings = [
        ("greedy", {"do_sample": False}),
        ("temperature 0.7, top_p 0.9", {"do_sample": True, "temperature": 0.7, "top_p": 0.9}),
        ("temperature 1.5", {"do_sample": True, "temperature": 1.5, "top_p": 1.0, "top_k": 0}),
    ]
    for name, kwargs in settings:
        print(f"--- {name}, 3 runs ---")
        for _ in range(3):
            # Write at most 15 new tokens. **kwargs passes on the options of this setting.
            out = model.generate(**inputs, max_new_tokens=15, **kwargs)
            # out[0] is the prompt followed by the new tokens. Cut the prompt off the front,
            # and turn the new tokens back into text.
            text = tokenizer.decode(out[0][inputs.input_ids.shape[1] :], skip_special_tokens=True)
            print(f"  {PROMPT}{text!r}")
        print()


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    main()
