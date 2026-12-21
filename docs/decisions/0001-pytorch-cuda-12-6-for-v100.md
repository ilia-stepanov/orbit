# 0001: Use PyTorch built for CUDA 12.6

**Date:** 2026-12-19 · **Status:** accepted

## Context

The server has 8 Tesla V100 GPUs (Volta, compute capability 7.0) with NVIDIA driver 580, which supports CUDA 13.0. CUDA 13 dropped support for compiling code for Volta, and newer PyTorch builds for CUDA 12.8 and later may leave Volta out too.

## Decision

Install PyTorch from the `cu126` wheel index, set in `[tool.uv.sources]` in `pyproject.toml`.

## Consequences

- PyTorch 2.14.1+cu126 includes `sm_70` kernels and runs on all 8 GPUs.
- Use fp16, not bf16: Volta has no bf16 hardware.
- Inference engines that require compute capability 8.0+ will not run here. Check Volta support before choosing one (the iteration *From our loop to an inference engine*).
