# 000 · Setup and first LLM call

`AI` · `Build` · [Phase 00: Talk to a model](README.md) · 30 minutes

**Goal:** prepare the server so our Python code can run, check how fast its graphics cards are, and get a first answer from a language model running on our own machine.

**You will learn:** how much memory a model needs, why the way numbers are stored (fp32, fp16, bf16) matters, what a token is, and why writing text with a model is slow.

**Words you need first:**

- **LLM** (large language model): a program that has read a huge amount of text and learned to guess the next word. ChatGPT and Claude are LLMs. We use **Qwen3-8B**, a free LLM made by Alibaba that we can run on our own server.
- **GPU** (graphics processing unit, or graphics card): a chip that can do thousands of small calculations at the same time. LLMs need it because they are mostly huge amounts of multiplication. Our server has 8 GPUs, of a model called **NVIDIA Tesla V100**, each with 32 GB of its own memory.
- **CPU** (central processing unit): the computer's main processor. Good at doing a few things quickly one after another, bad at doing millions of things at once.

## How to use this page

Everything for this iteration is on this one page. Work from top to bottom, and do not look at the answers before you have answered.

| Step | What you do | Time |
|---|---|---|
| [Quiz before](#quiz-before) | Answer 10 questions from what you know now, then check them | 5 min |
| [Theory](#theory) | Read the ideas behind this iteration | 5 min |
| [Practice](#practice) | Run the code and look at the results | 10 min |
| [Quiz after](#quiz-after) | Answer 10 questions about what you just did, then check them | 5 min |
| [Interview questions](#interview-questions) | Answer two out loud, then compare with the model answers | 5 min |
| [Finish](#finish) | Write down your scores and save your work | 1 min |
| [Answers](#answers) | All the answers, at the end of the page | |

## Quiz before

Answer from what you know now. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz before](#answers-quiz-before) at the end of this page. Guessing is fine: the point is to see what you already know.

A few words used below: an **LLM** (large language model) is a program that learned from lots of text to guess the next word, like ChatGPT. A **GPU** is a graphics card, the chip that runs the model. A **parameter** is one of the numbers the model learned during training.

**1.** A model has 8 billion parameters stored in fp16 (a format that uses 2 bytes for each number). Roughly how much GPU memory do the weights (all the parameters together) take?

- A. 4 GB
- B. 8 GB
- C. 16 GB
- D. 32 GB

**Your answer:** dont know

**2.** What is a token?

- A. One word, always
- B. A piece of text, often part of a word, that the model reads and writes as a single unit
- C. One character, always
- D. An API key (a password for using an online service) for the model

**Your answer:** B

**3.** What does `CUDA_VISIBLE_DEVICES=0` do when you put it in front of a command? (CUDA is NVIDIA's software for using its GPUs; our server has 8 GPUs, numbered 0 to 7.)

- A. Sets GPU 0 as the display GPU
- B. Turns off GPU 0
- C. Limits the program to 0 GB of memory
- D. Makes the program see only GPU 0

**Your answer:** dont know

**4.** Computers store decimal numbers in formats such as fp32 (4 bytes per number). Which format has the same range as fp32 (can hold numbers just as big) but keeps fewer digits?

- A. bf16
- B. fp64
- C. fp16
- D. int8

**Your answer:** dont know

**5.** Which part of a GPU speeds up fp16 matrix multiplication? (A matrix is a table of numbers; AI models are mostly multiplications of such tables.)

- A. NVLink
- B. Tensor Cores
- C. The video encoder
- D. The L2 cache

**Your answer:** dont know

**6.** A Python project lists the packages (ready-made code libraries) it needs. What is the main purpose of a lock file like `uv.lock`?

- A. Stops other users from editing the project
- B. Encrypts the dependencies
- C. Makes installation faster by skipping downloads
- D. Records the exact version of every package, so everyone installs the same thing

**Your answer:** dont know

**7.** When an LLM generates (writes) text one token at a time, what usually limits the speed?

- A. GPU memory bandwidth (how fast the GPU can read from its own memory)
- B. Network speed
- C. Disk speed
- D. CPU speed (the computer's main processor)

**Your answer:** maybe A

**8.** What is a chat template?

- A. A web page for chatting with the model
- B. A set of example conversations used for training
- C. The format, with special tokens, that marks system, user and assistant turns for a chat model
- D. A list of polite phrases the model must use

**Your answer:** dont know

**9.** "Compute capability" is the version number of a GPU's set of features. "Compute capability 7.0" identifies which NVIDIA GPU generation?

- A. Pascal
- B. Volta
- C. Ampere
- D. Hopper

**Your answer:** dont know

**10.** `generate(..., do_sample=False)` tells the model how to pick each next token. It means the model:

- A. Picks the most likely next token every time (greedy decoding)
- B. Generates without using the GPU
- C. Picks a random token every time
- D. Stops after one token

**Your answer:** dont know

**Done?** Check yourself in [Answers: quiz before](#answers-quiz-before), then come back and read the theory.

## Theory

What you need to know about graphics cards, memory and number formats to run a language model. No background needed: every new word is explained the first time it appears.

**Quick reminder.** An **LLM** (large language model) is a program that has learned, from a huge amount of text, to guess the next piece of text. It is made of billions of numbers called **parameters** or **weights**, learned during training. Qwen3-8B, the model we use, has about 8 billion ("8B"). Using a finished model to get answers is called **inference** (as opposed to **training**, which is how the model learned).

### 1. Why GPUs

Running an LLM is mostly one kind of math: **matrix multiplication**. A **matrix** is a table of numbers. Multiplying two big matrices means doing millions of small "multiply two numbers, add to a total" steps. The important part: those steps do not depend on each other, so they can all be done at the same time.

- A **CPU** (the computer's main processor) has a few dozen powerful **cores** (a core is one calculating unit). Like a few professors: very clever, but there are only a few of them.
- A **GPU** (graphics card) has thousands of simple cores that all do the same operation on different numbers at once. Like a stadium full of students each doing one multiplication. For matrix multiplication, the stadium wins by far.

**CUDA** is NVIDIA's software that lets programs run their own code on NVIDIA GPUs. A **kernel** is one small program that runs on the GPU, for example "multiply these two matrices". **PyTorch** (the main Python package for AI math) comes with thousands of ready-made kernels.

**Compute capability** is the version number of a GPU's set of features. Code for the GPU is **compiled** (translated into the GPU's own machine language) for a list of compute capabilities. If your GPU's number is not on that list, the code will not run on it. Like an app that only supports iPhones from a certain year on.

| Compute capability | Generation (NVIDIA's name) | Example GPU | Notes |
|---|---|---|---|
| 6.x | Pascal | P100 | No Tensor Cores |
| **7.0** | **Volta** | **V100 (ours)** | First Tensor Cores; fp16 only, no bf16 |
| 7.5 | Turing | T4 | |
| 8.x | Ampere | A100 | Adds bf16 |
| 9.0 | Hopper | H100 | Adds fp8 |

(Tensor Cores, fp16 and bf16 are explained below.)

In PyTorch, compute capability 7.0 is written **`sm_70`** (sm = streaming multiprocessor, NVIDIA's name for a group of GPU cores). `torch.cuda.get_arch_list()` shows which ones your PyTorch supports.

**Driver vs toolkit.** Two different pieces of NVIDIA software:

- The **driver** is the software that lets the operating system talk to the GPU. Ours is version 580. The command `nvidia-smi` shows the newest CUDA version this driver can handle (13.0).
- The **toolkit** is what GPU code is compiled with. PyTorch brings its own toolkit inside the package. Which one depends on the PyTorch **wheel** you install (a wheel is a ready-to-install package file). `cu126` means "built with CUDA 12.6".

**CUDA 13 dropped Volta**: PyTorch built with CUDA 13 contains no code for compute capability 7.0. So on our V100 we must install a `cu126` build. That is why `pyproject.toml` tells uv to download PyTorch from the `cu126` **index** (an index is a download server for packages).

### 2. The numbers that describe a GPU

| | What it measures | V100 |
|---|---|---|
| **Compute** | How many calculations per second, in **FLOPS** (floating-point operations per second). **TFLOPS** = trillions of them | 15.7 TFLOPS in fp32, 125 TFLOPS in fp16 with Tensor Cores |
| **Memory bandwidth** | How many bytes per second the GPU can read from its memory | 900 GB/s |
| **Memory size** | How much fits in the GPU's own memory (called **VRAM**) | 32 GB |

A job is **compute-bound** when the calculating is the slow part: it does a lot of math for each number it reads. Example: training, or reading a long prompt all at once.

A job is **memory-bound** when reading the data is the slow part: it reads a lot and does only a little math with each number. Example: writing tokens one at a time, where every token needs all 16 GB of weights read but only a little math on each.

Analogy: a cook who is very fast at chopping but whose ingredients are in a basement. If each dish needs one onion but ten trips downstairs, a faster knife does not help: the stairs are the limit. Knowing which one is your limit tells you what to improve.

#### Measuring GPU speed correctly

- **GPU work is asynchronous** (it does not make you wait). When Python tells the GPU "multiply these", it only puts the job in a queue and moves on at once, while the GPU is still working. To time the real work, call **`torch.cuda.synchronize()`**, which waits until the GPU has finished everything. Without it, you only measure how long it took to put the job in the queue, which is almost nothing.
- **Warm up first.** The very first run pays one-time costs: loading the kernels, reserving memory, picking the best method. Like the first time you open an app, it is slower. So run the job once, *then* start the timer. This untimed first run is called a **warm-up**.
- **Counting FLOPs of a matrix multiply.** Multiplying two n × n matrices (n rows, n columns) takes n³ multiplications and about n³ additions, so **2n³ operations**. Speed in TFLOPS = 2n³ ÷ seconds ÷ 10¹² (10¹² = one trillion). Example: n = 8192 gives 2 × 8192³ ≈ 1.1 trillion operations. If that takes 0.0118 seconds, the speed is 1.1 ÷ 0.0118 ≈ 93 TFLOPS.
- **Why fp16 is so much faster on the V100.** fp32 runs on the ordinary cores (CUDA cores, 15.7 TFLOPS). fp16 runs on **Tensor Cores**, special circuits that only do matrix multiplication in small number formats (125 TFLOPS). Half-size numbers alone would explain only about 2× faster; the Tensor Cores explain the rest. In real measurements you reach about 75–90% of the advertised top speed, which is why we saw 93, not 125.

### 3. Precision: how numbers are stored

Every parameter is a number with a decimal point, like 0.0371 or -1.25. The **format** decides how many bytes it takes, how big it can get (**range**) and how many digits are kept (**precision**). One **byte** = 8 **bits** (a bit is a single 0 or 1).

| Format | Bytes | Range (biggest number) | Precision | Used for |
|---|---|---|---|---|
| **fp32** | 4 | huge (about 3 × 10³⁸) | about 7 digits | The default; training on older systems |
| **fp16** | 2 | 65,504 | about 3 digits | Running and training on V100 |
| **bf16** | 2 | same as fp32 | about 2 digits | Training and running on A100 and newer |
| **int8** | 1 | −128 to 127 | whole numbers only | Shrunk (quantized) models |
| **int4** | 0.5 | −8 to 7 | whole numbers only | Heavily shrunk models |

("fp" = floating point, "bf" = brain float, named after Google Brain who invented it, "int" = integer, a whole number.)

A floating-point number is stored like scientific notation, 1.25 × 2³: an **exponent** (the power, which sets how big or small the number can be) and a **mantissa** (the digits, which set the precision).

- **bf16** keeps fp32's 8 exponent bits, so it can hold numbers just as big, but keeps fewer digits.
- **fp16** has only 5 exponent bits, so its biggest number is 65,504. Anything bigger **overflows**: it becomes "infinity" and breaks the calculation. Like a car's odometer that cannot go past 99,999.

That is why bf16 is preferred for training. But the V100 has no circuits for bf16, so on our server we use fp16.

**Quantization** means storing weights in fewer bits (int8 or int4) plus a **scale factor** (one number that converts them back to roughly the original values). The model gets 2–4× smaller and faster, and loses a little quality. Like saving a photo as a smaller JPEG.

### 4. GPU memory math

```
memory for the weights = number of parameters × bytes per parameter
```

Example: 8 billion parameters × 2 bytes (fp16) = 16 billion bytes = 16 GB.

| Model | fp16 | int4 |
|---|---|---|
| 8B | 16 GB | 4 GB |
| 32B | 64 GB | 16 GB |
| 70B | 140 GB | 35 GB |

When a model is answering people, it also needs the **KV cache**. As the model reads each token, every one of its **layers** (the model is a stack of about 36 processing steps, called layers) computes two lists of numbers for that token, called the **key** and the **value**. The KV cache stores them, so they are not recomputed for every new token. It grows with the length of each conversation × the number of conversations at once, and can become bigger than the weights. Add another 10–20% for working memory and the software itself.

**GB vs GiB:** 1 GB = 10⁹ = 1,000,000,000 bytes. 1 GiB = 1024³ = 1,073,741,824 bytes. `nvidia-smi` and PyTorch report GiB. So 16.4 GB = 15.3 GiB: the same amount in a different unit.

### 5. Why generating text is slow

To write each new token, the GPU must read **all** the weights from its memory once. So for one request:

```
best possible tokens per second ≈ memory bandwidth ÷ model size in bytes
V100, Qwen3-8B in fp16:  900 GB/s ÷ 16 GB ≈ 56 tokens/s
```

How to read it: if the GPU can read 900 GB per second and each token needs 16 GB read, it can make at most 900 ÷ 16 ≈ 56 tokens per second, no matter how fast it calculates.

Ways to go faster:

- **Quantization:** smaller weights mean fewer bytes to read per token. int4 weights are 4 GB, so the limit becomes about 225 tokens/s.
- **Batching:** answer many requests with each read of the weights. Like a bus instead of a car: the trip takes as long, but many people travel. The total tokens per second goes up a lot, though each single answer is not faster.
- **A better inference engine** (a program built only for running models fast, such as vLLM, llama.cpp or TensorRT-LLM): it uses faster kernels and manages memory more cleverly.

### 6. A first look at tokens and chat models

Iteration 001 goes deeper. For now:

- **Token:** a piece of text, often part of a word, that the model reads and writes as one unit. In English one token is about ¾ of a word. A **tokenizer** turns text into token numbers (IDs) and back. It is simple lookup work, so it runs on the CPU.
- **Chat template:** a chat model was trained on conversations written in one exact format, with **special tokens** (markers that are not real text) showing who is speaking: `<|im_start|>user ... <|im_end|>`. The function `tokenizer.apply_chat_template()` builds that format from a list of messages. If you skip it, the model will probably just continue your text instead of answering it.
- **`add_generation_prompt=True`** adds `<|im_start|>assistant` at the end of the prompt (the **prompt** is everything you send to the model). That is like writing "Assistant:" and leaving the rest blank, so the model writes an answer instead of more of the user's message.
- **Thinking models:** Qwen3 can first write its reasoning inside `<think>...</think>`, then answer. This helps with hard problems but costs many extra tokens and time. `enable_thinking=False` turns it off.
- **Greedy decoding** (`do_sample=False`): always pick the most likely next token, so the same prompt always gives the same answer. **Sampling** picks the next token randomly, weighted by how likely each one is, so answers vary.
- **bf16 weights on a V100:** Qwen3's files store the weights in bf16, which the V100 cannot calculate with. Loading with `dtype=torch.float16` converts them to fp16. Both use 2 bytes, so the memory needed stays the same.

### 7. Using several GPUs

When a model does not fit on one GPU, you split it:

- **Tensor parallelism:** cut each layer's matrices into pieces, one piece per GPU. The GPUs swap results after every layer, so they need a very fast connection like **NVLink** (a direct cable link between NVIDIA GPUs, much faster than the normal connection).
- **Pipeline parallelism:** put different layers on different GPUs, like an assembly line: GPU 0 does layers 1–18, GPU 1 does layers 19–36.

Our server is an NVIDIA **DGX-1**: one machine with 8 V100s and 2 CPUs. GPUs 0–3 are linked by NVLink and attached to one CPU; GPUs 4–7 to the other. Each CPU has its own nearby memory and devices; this layout is called **NUMA** (non-uniform memory access: some memory is "near", some "far"). Keep one model inside one group of four.

**Choosing GPUs:** `CUDA_VISIBLE_DEVICES` is an **environment variable** (a setting you give a program when you start it). `CUDA_VISIBLE_DEVICES=0` makes a program see only GPU 0. `CUDA_VISIBLE_DEVICES=4,5` makes it see only GPUs 4 and 5, which the program then calls 0 and 1. It does not turn any GPU off. It is the standard way to give each job its own GPUs on a shared server.

### 8. Reproducible environments

A project is **reproducible** if anyone can rebuild exactly the same setup on another computer. The tools:

- **Package:** ready-made code written by others, such as PyTorch. Packages often need other packages (**dependencies**), which need others again.
- **`pyproject.toml`:** the project's settings file. It lists what the project needs, with allowed version ranges, like `torch>=2.6` ("2.6 or newer").
- **Lock file (`uv.lock`):** records the exact version chosen for every package, including dependencies of dependencies. Like a recipe that says "Brand X flour, 500 g" instead of "some flour". Commit it.
- **Virtual environment (`.venv`):** a private folder of packages for this project only, so different projects cannot break each other. Never commit it: it is big, and `uv sync` can rebuild it.
- **uv:** a fast tool that handles all three. `uv sync` makes `.venv` match the lock file. `uv run` runs a command inside that environment.

**Git** is the tool that saves the history of the project. **What goes into git:** the code, `pyproject.toml` and `uv.lock`, everything needed to *rebuild* the project. **What stays out**, listed in the file **`.gitignore`**: `.venv/`, data, model weights and secrets (passwords and keys, kept in `.env`). They are too big, can be rebuilt, or must not be shared.

### Key terms

| Term | Meaning |
|---|---|
| **GPU** | Graphics card: a chip with thousands of simple cores that calculate at the same time |
| **CPU** | The computer's main processor: a few powerful cores |
| **Matrix** | A table of numbers; neural networks are mostly matrix multiplications |
| **CUDA** | NVIDIA's software that lets programs run code on its GPUs |
| **Kernel** | A small program that runs on the GPU, such as one matrix multiply |
| **Compute capability** | Version number of a GPU's features: 6.x Pascal, 7.0 Volta (V100), 7.5 Turing, 8.x Ampere (A100), 9.0 Hopper (H100) |
| **Tensor Core** | Special GPU circuit for very fast matrix multiplication in small number formats like fp16 |
| **FLOPS / TFLOPS** | Calculations (floating-point operations) per second / trillions of them |
| **Memory bandwidth** | How many bytes per second the GPU can read from its memory |
| **VRAM** | The GPU's own memory |
| **fp32 / fp16 / bf16** | Ways to store a decimal number in 4 / 2 / 2 bytes; bf16 has fp32's range but fewer digits |
| **Overflow** | A number too big for its format, which turns into "infinity" |
| **Quantization** | Storing weights in fewer bits (int8, int4) to save memory, at a small cost in quality |
| **Parameter** | One learned number in the model; "8B" = 8 billion of them |
| **Inference** | Using a trained model to get answers (as opposed to training it) |
| **KV cache** | Stored keys and values of earlier tokens, so they are not recomputed for each new token |
| **Compute-bound / memory-bound** | Slowed down by calculating / by reading memory |
| **Batching** | Handling many requests together, sharing each read of the weights |
| **Inference engine** | A program built only for running models fast (vLLM, llama.cpp) |
| **NVLink** | A fast direct connection between NVIDIA GPUs |
| **NUMA** | A layout where each CPU has its own nearby memory and devices |
| **Tensor / pipeline parallelism** | Splitting a model across GPUs by cutting each matrix / by giving each GPU different layers |
| **Package / dependency** | Ready-made code you install / a package that another package needs |
| **Lock file** | File that records the exact version of every package |
| **Virtual environment** | A private folder of packages for one project (`.venv`) |
| **uv** | A tool that installs Python and packages and keeps the lock file |
| **`sm_70`** | How CUDA names compute capability 7.0 (Volta) |
| **CUDA driver / toolkit** | Software that lets the system talk to the GPU / software that GPU code is compiled with |
| **Asynchronous execution** | Python queues GPU work and carries on without waiting for it to finish |
| **Warm-up** | An untimed first run that takes the one-time startup costs |
| **`CUDA_VISIBLE_DEVICES`** | A setting that chooses which GPUs a program can see |
| **Greedy decoding** | Always choosing the most likely next token |
| **Chat template** | The model's format for turning a list of messages into one piece of text |

### Common mistakes

- Timing GPU code without `torch.cuda.synchronize()`: you only measure how long it took to queue the work.
- Measuring without a warm-up run: the one-time startup cost makes the result look slow.
- Forgetting the KV cache when working out how many GPUs you need.
- Mixing up GB and GiB (they differ by about 7%).
- Thinking a GPU with more TFLOPS writes tokens faster. For one user, memory bandwidth matters more.

### Read more

- NVIDIA, [*Tesla V100 GPU Architecture*](https://images.nvidia.com/content/volta-architecture/pdf/volta-architecture-whitepaper.pdf) whitepaper (PDF): what Tensor Cores are and how they work.
- Hugging Face, [*LLM inference optimization*](https://huggingface.co/docs/transformers/llm_optims) guide in the Transformers documentation.
- Horace He, [*Making Deep Learning Go Brrrr From First Principles*](https://horace.io/brrr_intro.html): compute-bound vs memory-bound, clearly explained.
- [uv documentation](https://docs.astral.sh/uv/)

## Practice

All commands are typed in the **terminal** (the text window where you type commands to the computer).

### Before you start

You need the Qwen3-8B model files in the folder `~/models/Qwen3-8B` (`~` means your home folder). They are already downloaded on the server. They take about 16 GB: mostly the model's **weights**, the 8 billion numbers it learned during training ("8B" = 8 billion).

### 1. Install the environment (2 min)

A Python project needs Python itself plus many **packages** (also called libraries: ready-made code written by other people, such as PyTorch for GPU math). The set of exactly these things, installed for this project only, is called the **environment**.

```bash
cd ~/orbit
uv sync
```

- `cd ~/orbit` moves you into the project folder.
- **`uv`** is a tool that installs Python and packages. Think of it as an app store for Python code that also remembers exactly what it installed.
- `uv sync` makes the environment match the project's list of packages.

What `uv sync` does:

1. It reads [`pyproject.toml`](../../pyproject.toml), the project's settings file. ("toml" is just a simple text format for settings.) Among other things, it lists which packages the project needs and which versions are OK, for example `torch>=2.6` ("PyTorch version 2.6 or newer").
2. It installs Python 3.12 and every package into a hidden folder called **`.venv`** (virtual environment: a private box of packages for this project only, so it cannot clash with other projects).
3. It writes the exact version it chose for every package into **`uv.lock`** (the lock file). Next time, on any computer, `uv sync` installs exactly those versions, so everyone gets the same result.

Now open `pyproject.toml` and find the section `[tool.uv.sources]`. It tells uv where to download **PyTorch** from. (PyTorch is the main package for doing AI math on GPUs.) PyTorch comes in different builds for different versions of **CUDA**, NVIDIA's software that lets programs use the GPU. We force the build for **CUDA 12.6** (called `cu126`). Why: our V100 is an older GPU generation called **Volta** (released 2017), and the newer CUDA 13 builds no longer include code for it. With the wrong build, PyTorch would simply not work on our GPUs.

### 2. Check the GPUs (3 min)

```bash
uv run python scripts/check_gpu.py
```

`uv run python <file>` runs a Python file inside the project's environment, so it can use the packages we just installed.

Read [`scripts/check_gpu.py`](../../scripts/check_gpu.py). It does two things:

1. Lists the GPUs it can see.
2. Measures their speed: it multiplies two big tables of random numbers (**matrices**, 8192 × 8192 numbers each), once with numbers stored in **fp32** and once in **fp16**, and times it.

**fp32 and fp16** are two ways of storing a number with a decimal point. fp32 uses 32 bits (4 bytes) and is very precise. fp16 uses 16 bits (2 bytes): half the memory, a bit less precise. ("fp" = floating point, the computer's way of storing decimal numbers.)

Expected result on the V100:

```
torch.float32   matmul:  13.5 TFLOPS
torch.float16   matmul:  93.1 TFLOPS
```

- `matmul` = matrix multiplication.
- **TFLOPS** = trillions of calculations per second. (FLOPS = floating-point operations per second; T = tera = trillion.) So 93.1 TFLOPS is 93 trillion multiplications and additions every second.

**Why is fp16 about 7× faster?** The V100 has special circuits called **Tensor Cores** that only multiply fp16 matrices, and they are very fast at it. fp32 math runs on the ordinary circuits (**CUDA cores**). Half-size numbers alone would make it about 2× faster; the Tensor Cores give the rest. Since AI models are mostly matrix multiplication, this matters a lot: we will always use fp16 on this server.

### 3. Ask the LLM a question (5 min)

```bash
CUDA_VISIBLE_DEVICES=0 uv run python scripts/hello_llm.py
```

`CUDA_VISIBLE_DEVICES=0` in front of a command means "this program may only see GPU number 0". The other seven GPUs stay free for other jobs. It does not switch anything off; it only hides the other GPUs from this one program.

Read [`scripts/hello_llm.py`](../../scripts/hello_llm.py). It:

1. **Loads the tokenizer and the model.** The **tokenizer** cuts text into **tokens** (small pieces of text, often parts of words) and turns each piece into a number, because the model only understands numbers. The model's weights are loaded onto the GPU in **fp16**. The files store them in **bf16**, another 2-byte number format, but the V100 has no circuits for bf16, so we convert to fp16 while loading.
2. **Wraps the question in the chat template.** The model was trained on conversations written in one exact format, with special markers like `<|im_start|>user` (a user's message starts here) and `<|im_end|>` (the message ends here). The **chat template** is the recipe that puts your question into that format. Without it, the model does not realize it should answer.
3. **Generates the answer**: turns the text into tokens, lets the model write up to 200 new tokens (one at a time), and turns them back into text.

Expected result:

```
Loaded in 36s, GPU memory used: 15.3 GiB
Prompt is 29 tokens
...the answer...
51 tokens in 5.7s = 8.9 tokens/s
```

The **prompt** is everything we send to the model: here our question plus the chat-template markers, 29 tokens in total.

### 4. Do the memory math (3 min)

Where does 15.3 GiB come from? Check it yourself:

> 8.2 billion parameters × 2 bytes (fp16) = 16.4 GB = 15.3 GiB

- A **parameter** (= weight) is one number the model learned. Qwen3-8B has 8.2 billion of them.
- In fp16, each number takes 2 bytes. So the weights take 8.2 billion × 2 = 16.4 billion bytes.
- **GB vs GiB:** 1 GB = 1,000,000,000 bytes, but 1 GiB = 1024 × 1024 × 1024 = 1,073,741,824 bytes (computers like powers of 2). PyTorch reports GiB. 16.4 GB ÷ 1.074 = 15.3 GiB. Same amount, different unit, like miles and kilometers.

Other formats store each number in more or fewer bytes. **int8** and **int4** are whole-number formats used to shrink models (this is called **quantization**):

| Format | Bytes per number | Qwen3-8B | A 70B model |
|---|---|---|---|
| fp32 | 4 | 33 GB | 280 GB |
| fp16 / bf16 | 2 | 16 GB | 140 GB |
| int8 | 1 | 8 GB | 70 GB |
| int4 | 0.5 | 4 GB | 35 GB |

So a 70B model in fp16 does not fit on one of our 32 GB GPUs; it would need at least 5 of them.

A real server also needs extra memory for the **KV cache**: notes the model keeps about every token it has already read, so it does not have to re-read the whole conversation for every new word. It grows with every token of every conversation.

### 5. Ask why it is slow (2 min)

To write **each** new token, the GPU has to read **all** 16 GB of weights from its memory once. How fast the GPU can read its memory is called **memory bandwidth**. The V100 reads about 900 GB per second:

> 900 GB/s ÷ 16 GB per token ≈ 56 tokens per second, the best possible speed for one request

Think of a librarian who must walk through the whole library for every single word they write. Their writing speed depends on how fast they walk, not how fast they think.

We got about 9 tokens/s. The `generate()` function from the **`transformers`** package (the standard Python package for loading and running models) is simple, not fast. Later, in the iteration *From our loop to an inference engine*, we run the model with a real **inference engine** (a program built only for running models fast) and get much closer to 56.

The key idea of this iteration: **writing tokens is limited by how fast the GPU reads memory (memory bandwidth), not by how fast it calculates (compute).**

### What you built

- An environment that installs the same way on any machine and works on the V100 GPUs
- A script that measures GPU speed
- A first answer from an LLM running on our own server, with its memory use and speed measured

## Quiz after

These questions are about what you just built and measured. Write your answer on the **Your answer** line under each question. Answer all 10 first, and only then check them in [Answers: quiz after](#answers-quiz-after) at the end of this page.

**1.** `pyproject.toml` (the project's settings file) tells uv (the tool that installs our packages) to download PyTorch (the main package for AI math on GPUs) from the `cu126` index, the build made with CUDA 12.6. Why?

- A. CUDA 13 builds no longer include code for the V100 (compute capability 7.0)
- B. CUDA 12.6 is the newest version
- C. The `cu126` build is smaller to download
- D. uv cannot install PyTorch from PyPI (the normal download server for Python packages)

**Your answer:**

**2.** `check_gpu.py` times a matrix multiplication (multiplying two big tables of numbers). Why do we call `torch.cuda.synchronize()` before stopping the timer?

- A. GPU work runs asynchronously (Python does not wait for it); without it we would time only the launch, not the work
- B. To free GPU memory
- C. To make all 8 GPUs work together
- D. To copy the result to the CPU

**Your answer:**

**3.** Why does the benchmark (the speed test) run one matrix multiplication before starting the timer?

- A. To heat the GPU to working temperature
- B. To warm up: the first call pays one-time costs such as loading kernels (GPU programs) and reserving memory
- C. To check the result is correct
- D. It is not needed and could be removed

**Your answer:**

**4.** fp16 matrix multiplication reached about 93 TFLOPS (trillions of calculations per second) and fp32 about 13.5. What explains the gap?

- A. fp16 numbers are half the size, so it is exactly 2× faster
- B. The fp16 result is wrong
- C. The fp32 test used a smaller matrix
- D. fp16 runs on Tensor Cores, fp32 on ordinary CUDA cores

**Your answer:**

**5.** Qwen3-8B's weights are stored in bf16 in its files. Why do we load them as fp16?

- A. bf16 files cannot be read by transformers (the Python package that loads models)
- B. fp16 is more accurate
- C. The V100 has no bf16 hardware support
- D. fp16 uses less memory than bf16

**Your answer:**

**6.** The model used 15.3 GiB of GPU memory. Which calculation explains it?

- A. 8.2 billion parameters × 2 bytes
- B. 8.2 billion parameters × 4 bytes
- C. 36 layers × 4096 hidden size × 2 bytes
- D. 32 GiB ÷ 2 GPUs

**Your answer:**

**7.** What does `add_generation_prompt=True` do in `apply_chat_template` (the function that writes our messages in the model's chat format)?

- A. Asks the model to generate a new prompt
- B. Ends the prompt with the tokens that start the assistant's turn, so the model answers instead of continuing the user's message
- C. Adds a system prompt
- D. Adds an example answer

**Your answer:**

**8.** What does `enable_thinking=False` do for Qwen3?

- A. Makes the model answer at random
- B. Makes the model refuse hard questions
- C. Turns off the reasoning step the model would otherwise write before its answer
- D. Turns off the GPU

**Your answer:**

**9.** The V100 reads its memory at about 900 GB per second, and the model is 16 GB. What is the best possible speed for one request?

- A. About 9 tokens/s
- B. About 56 tokens/s
- C. About 900 tokens/s
- D. About 5,800 tokens/s

**Your answer:**

**10.** Which files should be committed to git (saved in the project's history)?

- A. Only the Python scripts
- B. Everything in the folder
- C. `.venv/` (the folder with the installed packages) and the model weights
- D. `pyproject.toml` and `uv.lock`

**Your answer:**

**Done?** Check yourself in [Answers: quiz after](#answers-quiz-after).

## Interview questions

After this iteration you can answer these. Pick two, say your answer out loud in under 2 minutes, then compare with the [model answers](#answers-interview-questions) at the end of this page.

The model answers use the real technical words, because an interviewer expects them. Each word is explained in plain English the first time it appears, so you know what you are saying. In the interview you say the technical word; the explanation is for you.

**Words used in the questions:**

- **LLM** (large language model): a program that has learned, from a huge amount of text, to guess the next piece of text. ChatGPT, Claude and Qwen3-8B (the model we run) are LLMs.
- **GPU** (graphics processing unit, or graphics card): a chip with thousands of simple calculators that all work at the same time. LLMs run on GPUs because they are mostly huge amounts of multiplication. Our server has 8 GPUs called NVIDIA V100, each with 32 GB of its own memory.

### AI engineering

**1. How do you estimate how much GPU memory you need to serve an LLM?**

(To **serve** a model means to run it so that people or programs can send it questions and get answers.)

**2. What is the difference between fp32, fp16, bf16 and int8? When would you use each?**

(These are four ways a computer can store a number. They differ in how many bytes each number takes and how exact it is.)

**3. Why is LLM inference usually memory-bound rather than compute-bound?**

(**Inference** = using a finished model to get answers. **Memory-bound** = slowed down mostly by reading data from memory. **Compute-bound** = slowed down mostly by doing the calculations.)

**4. What is a token, and why does tokenization matter in practice?**

(**Tokenization** = cutting text into the small pieces the model reads.)

### Data engineering and general

**5. How do you make a Python project reproducible?**

(**Reproducible** = anyone can rebuild exactly the same setup on another computer and get the same result.)

**6. What is the difference between a data warehouse and a data lake?**

(Both are places where a company keeps large amounts of data for analysis. The answer explains how they differ.)

### From the question banks

The folder [questions/](../../questions/) holds three lists of interview questions, with an estimate of how often each one is asked: **AI** (AI engineering), **DE** (data engineering) and **ML** (machine learning engineering). The number is the question's number in its list. This iteration prepares you for the questions below. Ask yourself each one. The last column says where on this page the answer is.

| Bank | Question | Where the answer is |
|---|---|---|
| AI 223 · ML 301 | How much GPU memory do you need to serve a model with 70 billion parameters in fp16, or in int8? What comes on top of the weights? | [Interview question 1](#answers-interview-questions) |
| AI 219 | Why is writing tokens (decoding) limited by memory, not by calculation? | [Interview question 3](#answers-interview-questions) |
| AI 243 | Why do we run models on GPUs and not on CPUs? | [Theory, part 1](#1-why-gpus) |
| AI 290 · ML 175 | fp16 or bf16: which one would you choose, and what is loss scaling? | [Interview question 2](#answers-interview-questions) |
| DE 184 | What do uv or Poetry give you, what does Docker add, and how do they make a project reproducible? | [Interview question 5](#answers-interview-questions) |

## Finish

1. Write your two quiz scores into the [progress table](../README.md#progress).
2. Save your work:

**Git** keeps the history of all changes to the project. A **commit** saves a snapshot of your changes with a message; **push** uploads it to GitHub.

```bash
git add -A
git commit -m "Iteration 000: environment, GPU check, first LLM call"
git push
```

`git add -A` selects all changed files for the snapshot. The file **`.gitignore`** lists what git should skip, such as the `.venv` folder.

## Answers

Open each part only after you have answered its questions.

### Answers: quiz before

**1. C.** Every parameter is one number. fp16 stores each number in 2 bytes. So 8 billion numbers × 2 bytes = 16 billion bytes = 16 GB. It is like asking how much space 8 billion two-letter words take: just multiply. The same model would take 32 GB in fp32 (4 bytes per number) and only 4 GB in int4 (half a byte per number).
*Why not the others:* A: 4 GB would be half a byte per number (int4). B: 8 GB would be 1 byte per number (int8). D: 32 GB would be 4 bytes per number (fp32).

**2. B.** A **tokenizer** (the program that prepares text for the model) cuts text into pieces from a fixed dictionary of about 150,000 entries. Common words are one piece (" the", " data"); rare words are cut into several ("strawberry" → `str | aw | berry`). Each piece is a token, and the model sees it as one number. On average, one token is about ¾ of an English word, so 100 words ≈ 130 tokens.
*Why not the others:* A: long or rare words are split into several tokens. C: only some tokens are single characters, such as digits. D: an API key is a password for an online service, nothing to do with tokens in this sense.

**3. D.** It is a setting you give a program when you start it: "you may only see GPU 0". The program then thinks the machine has one GPU. The other seven keep running and stay free for other jobs. On a shared server, this is the standard way to give each job its own GPUs. With `CUDA_VISIBLE_DEVICES=4,5` the program would see only GPUs 4 and 5, and call them 0 and 1.
*Why not the others:* A: our server has no screen; "display GPU" is not what this does. B: nothing is turned off; GPU 0 is the one being *used*. C: the number is a GPU's number, not an amount of memory.

**4. A.** A decimal number in a computer is stored like scientific notation (1.25 × 2³): an **exponent** (the power, which decides how big a number can be) and a **mantissa** (the digits, which decide precision). **bf16** ("brain float", invented by Google Brain) keeps fp32's 8 exponent bits, so it can hold numbers just as big, but only 7 bits of digits, about 2–3 decimal digits. fp16 has only 5 exponent bits, so its biggest number is 65,504; anything bigger "overflows" into infinity, like an odometer that cannot go past 99,999. That is why bf16 is preferred for training on GPUs that support it. (Our V100 does not.)
*Why not the others:* B: fp64 has a *bigger* range and *more* digits than fp32. C: fp16 has a much smaller range (max 65,504). D: int8 stores only whole numbers from −128 to 127.

**5. B.** **Tensor Cores** are special circuits inside the GPU built only for multiplying matrices in small number formats like fp16. On our V100 they make fp16 about 7× faster than fp32 (we measured 93 vs 13.5 TFLOPS, trillions of calculations per second). The V100 was the first GPU to have them.
*Why not the others:* A: NVLink is a fast cable link *between* GPUs, not a calculating unit. C: the video encoder compresses video, for example for streaming. D: the L2 cache is a small fast memory that helps all operations a bit, not fp16 specifically.

**6. D.** `pyproject.toml` (the project's settings file) says which versions are allowed, for example `torch>=2.6` ("2.6 or newer"). That is a range: today you might get 2.14, next year 3.0. The lock file records exactly which version was chosen for every package, including **dependencies of dependencies** (packages that your packages need). Like a recipe that says "Brand X flour, 500 g" instead of "some flour". Then everyone who installs the project gets exactly the same thing, and "it works on my machine" problems disappear. Commit it to git.
*Why not the others:* A: "lock" here means fixing versions, not locking people out. B: nothing is encrypted; the lock file is plain text you can read. C: it does not skip downloads (although knowing exact versions can make installing a bit quicker).

**7. A.** To write each new token, the GPU must read **all** the model's weights (16 GB for our model) from its memory, but does only a little math with each number. So the slow part is reading, not calculating. Our V100 reads about 900 GB per second: 900 ÷ 16 ≈ 56 tokens per second at most. Like a librarian who has to walk through the whole library for every word they write: walking speed decides the writing speed.
*Why not the others:* B: our model runs on the same machine, so there is no network in between. C: the disk is used once, to load the model; after that everything is in GPU memory. D: the CPU only prepares the work; the model runs on the GPU.

**8. C.** A chat model was trained on conversations written in one exact format, with **special tokens** (markers that are not real text) showing who speaks: `<|im_start|>user` ... `<|im_end|>`. The roles are **system** (background instructions from the developer), **user** (the person) and **assistant** (the model). The chat template is the recipe that writes a list of messages in that format. If you use a different format, answers get worse. The tokenizer stores the template, so you do not have to write it by hand.
*Why not the others:* A: that would be a chat app, not a template. B: training data is the examples the model learned from; the template is only the format. D: politeness is something the model learned, not a template.

**9. B.** Each NVIDIA GPU generation has a name and a number: Pascal is 6.x, **Volta is 7.0** (our V100), Turing 7.5, Ampere 8.x (A100), Hopper 9.0 (H100). GPU code is compiled (translated into machine language) for a list of these numbers. If your GPU's number is not on a library's list, that library will not run on your GPU. That is exactly why we had to choose a PyTorch build that still supports 7.0.
*Why not the others:* A: Pascal is 6.x (for example the P100). C: Ampere is 8.x (A100). D: Hopper is 9.0 (H100).

**10. A.** For each next token, the model gives every possible token a score. `do_sample=False` means: no dice roll, always take the token with the highest score. This is called **greedy decoding**. Because there is no randomness, the same prompt always gives the same answer. With **sampling** (`do_sample=True`), the model picks randomly, weighted by the scores, so answers vary. Iteration 001 covers this in detail.
*Why not the others:* B: where the model runs is set when you load it, not here. C: that is closer to sampling, which this setting turns *off*. D: the length is set by `max_new_tokens`.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress).

Now go back up and read the [theory](#theory).

### Answers: quiz after

**1. A.** GPU code has to be **compiled** (translated into the GPU's machine language) separately for each GPU generation. Each PyTorch build contains compiled code for a list of generations; `check_gpu.py` prints that list, and for us it must include `sm_70`, the name for compute capability 7.0 (Volta, our V100). PyTorch builds made with CUDA 13 dropped Volta from the list, so on our GPUs they would not work at all. The CUDA 12.6 build still includes it. Like an app that stopped supporting old phones: you have to install the older version that still runs on yours.
*Why not the others:* B: CUDA 13 is newer than 12.6. C: size is not the reason; the reason is whether it runs on our GPU at all. D: uv can install from PyPI; we point it elsewhere only because we need this specific build.

**2. A.** When Python says "multiply these", the GPU work is only put in a queue, and Python moves on at once, while the GPU is still busy. This is called **asynchronous** execution. If we stopped the timer then, we would measure only how long it took to *queue* the job, almost nothing, and get an impossibly high speed. `torch.cuda.synchronize()` waits until the GPU has really finished. Like timing a pizza delivery: you stop the clock when the pizza arrives, not when you hang up the phone. Forgetting it is the most common mistake in GPU speed tests.
*Why not the others:* B: freeing memory is done differently, and has nothing to do with timing. C: the test uses one GPU; synchronize just waits for it. D: the result stays on the GPU; we never copy it.

**3. B.** The very first run is slow for reasons that have nothing to do with normal speed: the GPU programs (**kernels**) have to be loaded, memory has to be reserved, and the best method for this matrix size is chosen. Like the first time you open an app on your phone. So we run once without timing (the **warm-up**), then measure. Otherwise the result would look slower than the GPU really is.
*Why not the others:* A: GPUs do not need to warm up physically. C: the script never checks the result. D: without it, the measurement includes the one-time cost and is wrong.

**4. D.** If it were only about smaller numbers, fp16 would be about 2× faster, because there are half as many bytes to move. We saw about 7×. The rest comes from **Tensor Cores**: special circuits on the V100 that only multiply matrices in fp16, rated at 125 TFLOPS. fp32 runs on the ordinary circuits (**CUDA cores**), rated at 15.7. Real measurements reach about 75–90% of the rating: 93 of 125, 13.5 of 15.7.
*Why not the others:* A: that would give 2×, not 7×. B: 93 is a normal result for a V100. C: both tests use the same 8192 × 8192 matrices.

**5. C.** bf16 circuits arrived with the Ampere generation (A100, compute capability 8.0). Our V100 is older and cannot calculate in bf16. So we convert the weights to fp16 while loading (`dtype=torch.float16`). Both formats use 2 bytes per number, so the memory is the same. The conversion is usually safe for running a model, but because fp16's biggest number is only 65,504, a very large value can, in rare cases, overflow (become "infinity").
*Why not the others:* A: transformers reads bf16 files fine. B: fp16 keeps slightly more digits, but that is not why; we would use bf16 if the GPU supported it. D: both use 2 bytes per number.

**6. A.** Each parameter (learned number) takes 2 bytes in fp16: 8.2 × 10⁹ × 2 = 16.4 × 10⁹ bytes = 16.4 GB. PyTorch reports in **GiB**, where 1 GiB = 1024³ = 1,073,741,824 bytes instead of 1,000,000,000: 16.4 ÷ 1.074 = 15.3 GiB. Same amount, different unit, like miles and kilometers. At this point the weights are almost all the memory used; the **KV cache** (the model's saved notes about tokens it has already read) adds more as conversations get longer.
*Why not the others:* B: 4 bytes would be fp32: about 33 GB. C: that is the size of a much smaller piece of the model, a few hundred thousand bytes. D: the model runs on one GPU, and the 32 GiB is the GPU's size, not the model's.

**7. B.** The chat template writes the conversation as text with markers: `<|im_start|>user ... <|im_end|>`. `add_generation_prompt=True` adds one more line at the end: `<|im_start|>assistant`. That is like writing "Assistant:" and leaving the rest blank, so the obvious next thing is the assistant's answer. Without it, the model may keep writing as if it were still the user. Try it: change it to `False` and see what happens.
*Why not the others:* A: the model answers our prompt; it does not make a new one. C: a system prompt (background instructions) is a separate message you add yourself. D: nothing is added except the start of the assistant's turn.

**8. C.** Qwen3 can "think out loud" first: it writes its reasoning between `<think>` and `</think>`, and only then the answer. That often helps with hard questions, but costs many extra tokens, and every token takes time. For a short, fast answer we turned it off with `enable_thinking=False`. (In Iteration 001 we see how: the template adds an empty `<think></think>`, so the model skips straight to the answer.)
*Why not the others:* A: randomness is controlled by sampling settings, not this. B: the model still answers any question, just without written reasoning first. D: the GPU is still used for everything.

**9. B.** To write each token, the GPU has to read all 16 GB of weights once. If it can read 900 GB per second, it can do that at most 900 ÷ 16 ≈ 56 times per second: 56 tokens per second. We measured about 9, so the simple `generate()` function leaves a lot of speed unused. Servers get much higher totals with **batching**: answering many requests with each read of the weights, like a bus instead of a car.
*Why not the others:* A: 9 is what we *measured*, not the best possible. C: 900 is the bandwidth in GB/s, not tokens. D: 5,800 would need the model to be 100× smaller.

**10. D.** Commit everything needed to *rebuild* the project: the code, the settings file (`pyproject.toml`) and the lock file (`uv.lock`, the exact version of every package). Anyone can then run `uv sync` and get the same setup. The `.venv/` folder, data and model weights are huge and can be rebuilt or downloaded again, so the file `.gitignore` tells git to skip them. Secrets (passwords, keys) also stay out.
*Why not the others:* A: without `pyproject.toml` and `uv.lock`, nobody knows which packages to install. B: that would include `.venv/` and possibly secrets. C: those are exactly the things to keep out: big and rebuildable.

**Score: ___ / 10.** Write it in the [progress table](../README.md#progress) next to your quiz-before score.

Next: the [interview questions](#interview-questions).

### Answers: interview questions

Read these only after you have answered out loud.

#### 1. How do you estimate how much GPU memory you need to serve an LLM?

Start with the weights: parameters × bytes per parameter. A 70B model in fp16 needs 140 GB; in int4 about 35 GB.

*Plain explanation:*

- **Parameters** (also called **weights**) are the numbers the model learned during training. "70B" means 70 billion of them. All of them must sit in GPU memory while the model runs.
- **Bytes per parameter** depends on the number format. **fp16** uses 2 bytes per number. **int4** uses half a byte (4 bits; a **bit** is a single 0 or 1, and 8 bits make one byte).
- How to read the formula: memory = how many numbers × how big each number is. 70 billion × 2 bytes = 140 billion bytes = 140 GB. 70 billion × 0.5 bytes = 35 GB.
- Our own example: Qwen3-8B has 8.2 billion parameters. 8.2 billion × 2 bytes = 16.4 GB, which PyTorch showed as 15.3 GiB (a **GiB** is a slightly bigger unit than a GB: 1,073,741,824 bytes instead of 1,000,000,000).

Then add the **KV cache**: for every token in every active request, each layer stores a key and a value vector. It grows with context length × number of concurrent requests, and for long contexts it can be bigger than the weights.

*Plain explanation:*

- A **token** is a small piece of text, often part of a word, that the model reads and writes as one unit.
- A model is a stack of processing steps called **layers** (Qwen3-8B has 36). For each token it reads, every layer computes two lists of numbers, called the **key** and the **value**. A list of numbers like this is called a **vector**.
- The **KV cache** (K = key, V = value) stores these lists so the model does not have to recompute them for every new token. Like taking notes while reading a book, so you do not reread from page 1 each time you turn a page.
- **Context length** = how many tokens one conversation has so far. **Concurrent requests** = how many conversations the server handles at the same moment. The cache grows with both, multiplied: twice as long conversations and twice as many of them means four times the cache.
- With very long conversations and many users, these notes can take more memory than the model itself.

Add 10–20% for activations and framework overhead. Then pick GPUs: for example, a 70B fp16 model needs at least 2× 80 GB GPUs, or 8× 32 GB V100s with tensor parallelism.

*Plain explanation:*

- **Activations** are the in-between results the model computes while working, like scrap paper during a math test. **Framework overhead** is memory that the software itself (for example **PyTorch**, the main Python package for AI math) uses for its own bookkeeping.
- Example: 140 GB of weights + 15% ≈ 161 GB, before the KV cache.
- One 80 GB GPU is too small for 140 GB, so you need at least two (160 GB). With our 32 GB V100s, 140 GB needs at least 5; in practice you use 8 to leave room for the KV cache and because splitting works best in powers of 2.
- **Tensor parallelism** is how you split one model across several GPUs: each layer's tables of numbers are cut into pieces, one piece per GPU, and the GPUs swap results after every layer. Like eight people each solving one part of the same big sum, then adding their parts together.

#### 2. What is the difference between fp32, fp16, bf16 and int8? When would you use each?

First, the words. "fp" means **floating point**: the computer's way of storing a number with a decimal point, like scientific notation (1.25 × 2³). It has an **exponent** (the power, which sets how big or small a number can be: the **range**) and a **mantissa** (the digits, which set how exact it is: the **precision**). "int" means **integer**, a whole number. The number after the letters is how many bits each number uses.

- **fp32:** 4 bytes, full precision. The safe default for training, but slow and large.
  - *Plain:* about 7 exact digits and can hold enormous numbers (up to about 3 × 10³⁸). **Training** is how a model learns its weights. fp32 is safe but each number takes 4 bytes, and the GPU calculates with it slowly: on our V100 we measured 13.5 TFLOPS (**TFLOPS** = trillions of calculations per second).
- **fp16:** 2 bytes, small range. Fast on Tensor Cores; in training it needs loss scaling to avoid underflow (tiny numbers rounding to zero).
  - *Plain:* half the memory of fp32, about 3 exact digits, and the biggest number it can hold is 65,504. **Tensor Cores** are special circuits in the GPU that only do matrix multiplication (multiplying big tables of numbers) in small formats like fp16, very fast: on our V100 fp16 reached 93.1 TFLOPS, about 7× faster than fp32.
  - **Overflow** means a number gets bigger than the format can hold and turns into "infinity", which breaks the calculation. Like a car's odometer that cannot go past 99,999.
  - **Loss scaling** is the fix used in training. The **loss** is the number that says how wrong the model is; training uses it to compute tiny corrections. In fp16 those tiny numbers can be too small to store and turn into zero. So you multiply the loss by a big factor (for example 1,024) to keep the numbers in range, then divide the corrections by the same factor afterwards. The factor is lowered automatically if anything overflows.
- **bf16:** 2 bytes, same range as fp32 with less precision. The standard for training and inference on Ampere and newer GPUs.
  - *Plain:* "bf" = brain float, invented at Google Brain. It keeps fp32's exponent, so it can hold numbers just as big as fp32 and does not overflow, but it keeps only about 2 exact digits. **Inference** = using a finished model to get answers. **Ampere** is NVIDIA's GPU generation from 2020 (for example the A100); it was the first to have bf16 circuits.
- **int8 / int4:** quantized. 2–4× smaller than fp16, used for inference to fit bigger models or run faster, with a small loss in quality.
  - *Plain:* **quantization** means storing weights as small whole numbers (int8 = 1 byte, range −128 to 127; int4 = half a byte, range −8 to 7) plus a **scale factor**, one number that converts them back to roughly the original values. Example: Qwen3-8B is 16 GB in fp16, 8 GB in int8, 4 GB in int4. Like saving a photo as a smaller JPEG: much smaller, slightly less sharp.

On older GPUs like the V100 you use fp16, because there is no bf16 hardware.

*Plain:* the V100 belongs to the older **Volta** generation (2017), which has no circuits for bf16. Qwen3's files store the weights in bf16, so we convert them to fp16 while loading. Both use 2 bytes, so the memory needed stays the same.

#### 3. Why is LLM inference usually memory-bound rather than compute-bound?

First, the words. A job is **compute-bound** when calculating is the slow part: it does a lot of math for each number it reads. A job is **memory-bound** when reading data from memory is the slow part: it reads a lot and does only a little math with each number. Analogy: a cook with a very fast knife whose ingredients are in the basement. If every dish needs ten trips downstairs, a faster knife does not help: the stairs are the limit.

Generation has two phases. **Prefill** processes the whole prompt in parallel: lots of math per weight, so it is compute-bound. **Decode** makes one token at a time, and for each token the GPU reads every weight but does only a little math with it. So decode speed ≈ memory bandwidth ÷ model size.

*Plain explanation:*

- The **prompt** is everything you send to the model (in our run, 29 tokens). **Prefill** is the model reading the prompt. It can handle all 29 tokens at once ("in parallel"), so each weight it reads is used 29 times. Lots of math per read, so the calculating is the limit.
- **Decode** is the model writing its answer. It can only write one token at a time, because each new token depends on the one before. For each token it must read all the weights (16 GB for Qwen3-8B), but uses each one only once. Little math per read, so reading memory is the limit.
- **Memory bandwidth** is how many bytes per second the GPU can read from its memory. The V100 reads about 900 GB per second.
- How to read the formula: if the GPU can read 900 GB per second and each token needs 16 GB read, it can write at most 900 ÷ 16 ≈ 56 tokens per second, however fast it calculates. Like a librarian who must walk through the whole library for every word they write: their writing speed depends on how fast they walk, not how fast they think.
- (We measured only 8.9 tokens/s, because the simple `generate()` function from the **`transformers`** package, the standard Python package for running models, is not built for speed. 56 is the upper limit.)

The fixes all raise the math done per byte read: **batching** many requests together, **quantization** (fewer bytes to read), and **speculative decoding** (check several tokens per read).

*Plain explanation:*

- **Batching:** answer many requests with each read of the weights. Like a bus instead of a car: the trip takes as long, but many people travel. Total tokens per second goes up a lot, though each single answer is not faster.
- **Quantization:** store the weights in fewer bytes. With int4, Qwen3-8B is 4 GB instead of 16 GB, so the limit becomes about 900 ÷ 4 = 225 tokens per second.
- **Speculative decoding:** a small, fast "draft" model guesses the next few tokens, then the big model checks all of those guesses in one read of its weights, the same way prefill handles many tokens at once. If the guesses are right, you get several tokens for the price of one read. Like a student writing a draft answer and the teacher checking several lines in one look.

#### 4. What is a token, and why does tokenization matter in practice?

A token is a unit from the model's fixed vocabulary, usually a word or part of a word, built with an algorithm such as BPE. It matters because:

*Plain explanation:* the model has a fixed list of text pieces it knows, called its **vocabulary** (Qwen3 knows about 150,000). Each piece has a number (its ID), because the model only works with numbers. The **tokenizer** is the part that turns text into these numbers and back. In English, one token is about ¾ of a word; for example "unbelievable" might be cut into "un", "believ", "able". **BPE** (byte-pair encoding) is the usual way the vocabulary is built: start from single letters, then repeatedly glue together the pair of pieces that appears most often in a lot of text, until the list is big enough. So common words become one token and rare words are made of several.

- **Cost and limits** are counted in tokens: context windows, API prices, speed.
  - *Plain:* the **context window** is the most tokens a model can look at at once (prompt plus answer). An **API** (application programming interface) is the way a program talks to a model over the internet, and paid ones charge per token, for example a price per million tokens. Speed is measured in tokens per second, like our 8.9 tokens/s.
- **Languages differ:** non-English text and code often need more tokens per word.
  - *Plain:* the vocabulary was built mostly from English text, so English words are often one token, while a Russian or Hindi word may be cut into several. The same sentence then costs more, is slower, and fills the context window faster. Code has many symbols and spaces that also take tokens.
- **Quirks:** models struggle with tasks like counting letters, because they see tokens, not characters.
  - *Plain:* a **character** is one letter or symbol. If "strawberry" reaches the model as two or three token numbers, the model never sees the separate letters, so "how many r's are in strawberry?" is hard for it. Like being asked to count letters in a word you only ever heard spoken.

#### 5. How do you make a Python project reproducible?

Declare dependencies in `pyproject.toml` and commit a **lock file** with exact versions (uv, Poetry or pip-tools). Pin the Python version. For system-level things like CUDA, use a container image. Keep data and models out of git, but make them easy to fetch with a script. Then a new machine reaches the same state with one command, like `uv sync`.

*Plain explanation:*

- **Dependencies** are the **packages** (ready-made code written by others, such as PyTorch) that your project needs, plus the packages those need, and so on.
- **`pyproject.toml`** is the project's settings file. It lists the packages and which versions are allowed, for example `torch>=2.6` ("PyTorch 2.6 or newer").
- A **lock file** (ours is `uv.lock`) records the exact version chosen for every package, including dependencies of dependencies. Like a recipe that says "Brand X flour, 500 g" instead of "some flour". To **commit** it means to save it into git (below), so everyone gets the same file.
- **uv**, **Poetry** and **pip-tools** are tools that install packages and write lock files. We use uv.
- **Pin the Python version** = write down exactly which Python to use (we use 3.12), because code can behave differently on another version.
- **CUDA** is NVIDIA's software that lets programs use the GPU. It lives in the operating system, outside Python, so a Python lock file cannot control it. A **container image** (for example a Docker image) is a packed copy of a whole small system: operating system, CUDA and your code. Anyone who runs it gets the exact same setup, like shipping a whole furnished room instead of a list of furniture.
- **Git** is the tool that saves the history of the project. Data and model weights stay out of it because they are huge (our model is 16 GB) and can be downloaded again. A short script that downloads them makes that easy.
- `uv sync` reads the lock file and installs exactly those versions into **`.venv`** (a **virtual environment**: a private folder of packages for this project only). One command, same result on every machine.

#### 6. What is the difference between a data warehouse and a data lake?

A **data warehouse** stores cleaned, structured data in a fixed schema, designed for fast SQL analytics (Snowflake, BigQuery, Redshift). The schema is applied when data is written: *schema-on-write*.

*Plain explanation:*

- **Structured data** = data in tables with rows and columns, like a spreadsheet.
- A **schema** is the fixed plan of a table: which columns it has and what type each one is (for example "date", "number", "text"). Like the printed form you must fill in at a doctor's office.
- **SQL** (structured query language) is the standard language for asking questions of tables, for example "total sales per month". **Analytics** = answering business questions with data.
- **Snowflake**, **BigQuery** (Google) and **Redshift** (Amazon) are popular data warehouse products.
- **Schema-on-write:** data is checked and cleaned against the schema *before* it is saved. Bad rows are rejected at the door. Like a library that only accepts books once they are labeled and shelved correctly: slower to add, very fast to find.

A **data lake** stores raw data of any kind (files like Parquet, JSON, images) cheaply in object storage such as S3. The schema is applied when data is read: *schema-on-read*.

*Plain explanation:*

- **Raw data** = data as it arrived, not cleaned yet.
- **Parquet** is a file format for tables that stores data column by column, so it is compact and fast to read. **JSON** is a common text format for data, like `{"name": "Ann", "age": 14}`.
- **Object storage** is cheap cloud storage for files of any kind. **S3** is Amazon's object storage service.
- **Schema-on-read:** anything can be saved; the structure is worked out only when someone reads the data. Like a big storage room where you throw everything in boxes: cheap and fast to add, but you have to sort it each time you look for something.

A **lakehouse** (Delta Lake, Apache Iceberg) adds warehouse features, such as transactions and schema enforcement, on top of lake storage. This is where the industry is heading.

*Plain explanation:*

- A **lakehouse** keeps the cheap files of a lake but adds the rules of a warehouse. **Delta Lake** and **Apache Iceberg** are open table formats that do this: they add a small record next to the files saying which files make up the table and what its schema is.
- A **transaction** is a change that happens completely or not at all. Like a bank transfer: the money must never leave one account without arriving in the other. Without transactions, a crash halfway through a write could leave half-written data.
- **Schema enforcement** = rejecting data that does not match the schema, as a warehouse does.
- So you get cheap storage of a lake and the reliability of a warehouse in one place, which is why companies are moving to it.

*This is the question we asked the LLM in this iteration. Compare its answer with this one.*

---

<!-- nav:start (written by scripts/build_roadmap.py, do not edit by hand) -->
**Next:** [001 · Tokens and generation](001-tokens-and-generation.md) · [Phase 00: Talk to a model](README.md) · [Roadmap](../../ROADMAP.md)

**Next milestone:** *Your first model predicts which orders will arrive late.* (The first model, end to end, in 22 iterations)
<!-- nav:end -->
