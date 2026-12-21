"""Check that PyTorch can see and use the GPUs, and measure how fast they are.

Run:  uv run python scripts/check_gpu.py

What the script does:
    1. Prints which PyTorch is installed and which GPU generations it can run on.
    2. Lists every GPU it can see.
    3. Times a big matrix multiplication twice: with fp32 numbers and with fp16 numbers.

Words used below:
    GPU      graphics card: a chip with thousands of small calculators that work at the same time
    PyTorch  the main Python package for AI math; in code its name is `torch`
    CUDA     NVIDIA's software that lets programs run on NVIDIA GPUs
    matrix   a table of numbers
    fp32     a way to store a number with a decimal point in 4 bytes
    fp16     the same in 2 bytes: half the memory, a little less exact
"""

import time  # the stopwatch

import torch


def main() -> None:
    # --- 1. Which PyTorch is this, and which GPUs was it built for? ---------------------------
    # PyTorch comes in several builds. Each build holds GPU code for a list of GPU generations.
    # Our V100 cards are the generation that CUDA calls "sm_70", so "sm_70" must be in the list.
    print(f"PyTorch {torch.__version__}, built for CUDA {torch.version.cuda}")
    print(f"Compiled GPU architectures: {torch.cuda.get_arch_list()}")

    # is_available() is True only if a GPU is there and its driver works. (A driver is the
    # program that lets the operating system talk to a piece of hardware.) If not, stop here.
    if not torch.cuda.is_available():
        raise SystemExit("No GPU visible. Check the driver with `nvidia-smi`.")

    # --- 2. List the GPUs ---------------------------------------------------------------------
    # device_count() is the number of GPUs this program can see: 8 on our server, or fewer if
    # the setting CUDA_VISIBLE_DEVICES hides some of them.
    for i in range(torch.cuda.device_count()):
        props = torch.cuda.get_device_properties(i)  # the facts about GPU number i
        # total_memory is in bytes. One GiB is 1024 × 1024 × 1024 bytes (written 1024**3),
        # so dividing by it gives the size in GiB.
        # "Compute capability" is the version number of the GPU's features: 7.0 for a V100.
        print(
            f"GPU {i}: {props.name}, {props.total_memory / 1024**3:.0f} GiB, "
            f"compute capability {props.major}.{props.minor}"
        )

    # --- 3. Measure the speed -----------------------------------------------------------------
    # The test: multiply two tables of random numbers, each with 8192 rows and 8192 columns.
    # We do it twice, with fp32 numbers and with fp16 numbers.
    # V100 Tensor Cores (special circuits for multiplying matrices) only speed up fp16.
    n = 8192
    for dtype in (torch.float32, torch.float16):  # dtype = data type: how each number is stored
        # torch.randn(n, n) makes a table of random numbers with n rows and n columns.
        # device="cuda" creates it in the GPU's memory, not in the computer's main memory.
        a = torch.randn(n, n, device="cuda", dtype=dtype)
        b = torch.randn(n, n, device="cuda", dtype=dtype)

        # Warm-up. The first multiplication is slow, because the GPU has to load its programs
        # and reserve memory. We run it once without timing it, so that these one-time costs
        # are not counted. (matmul = matrix multiplication.)
        torch.matmul(a, b)  # warm-up

        # GPU work is asynchronous: Python hands the job to the GPU and goes on at once, without
        # waiting for the result. synchronize() waits until the GPU has really finished.
        # Without it we would start and stop the stopwatch at the wrong moments.
        torch.cuda.synchronize()

        start = time.perf_counter()  # start the stopwatch
        for _ in range(10):  # multiply 10 times, to get a steadier average
            torch.matmul(a, b)
        torch.cuda.synchronize()  # wait until all 10 are really done
        seconds = (time.perf_counter() - start) / 10  # the time of one multiplication

        # How many calculations was one multiplication? The result has n × n numbers. For each
        # of them the GPU does n multiplications and n additions. That is 2 × n × n × n in
        # total, written 2 * n**3. Dividing by the time gives calculations per second (FLOPS).
        # Dividing by 1e12 (a trillion) gives trillions per second: TFLOPS.
        tflops = 2 * n**3 / seconds / 1e12
        # {dtype!s:15} prints the name of the data type, padded to 15 characters,
        # so that the two result lines are aligned.
        print(f"{dtype!s:15} matmul: {tflops:5.1f} TFLOPS")


# Run main() when this file is started as a program, but not when another file imports it.
if __name__ == "__main__":
    main()
