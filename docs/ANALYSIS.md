# Binary 32-Bit Floating-Point Machine Analysis

This document analyzes the design, algorithms, and test results of the application.

## Table of Contents

- [1. System Architecture](#1-system-architecture)
- [2. Design Decisions](#2-design-decisions)
- [3. Verification and Test Suite](#3-verification-and-test-suite)
- [4. Test Cases and Screenshots](#4-test-cases-and-screenshots)
  - [4.1 Conversion (Round to Nearest)](#41-conversion-round-to-nearest)
  - [4.2 Rounding](#42-rounding)
  - [4.3 Arithmetic: Addition](#43-arithmetic-addition)
  - [4.4 Arithmetic: Multiplication](#44-arithmetic-multiplication)
- [5. Observations](#5-observations)

## 1. System Architecture

The application separates floating-point computation from the web interface.
The `fp32` package computes exact values, bit patterns, and step traces.
The `views` package renders inputs, bit-field cards, tables, and step lists in NiceGUI.
The `main.py` file configures the server and mounts the three application tabs.

## 2. Design Decisions

### Exact Rational Math

All `fp32` modules use Python `int`, `Fraction`, and `Decimal` types.
They avoid Python `float` because `float` uses binary64 rounding before binary32 rounding.
This design preserves exact remainders and guard, round, and sticky bits.

### Conversion and Binary32 Rounding

The `fp32/processor.py` module parses decimal strings and special values (`inf`, `nan`, `snan`).
The `round_fraction` function normalizes magnitudes and fixes subnormal spacing at `2^-149`.
It handles rounding carries, subnormal promotion, underflow to zero, and overflow clamping.

### Positional Rounding

The `fp32/rounding.py` module scales inputs by `base^n` into exact integers.
It maps truncation, ceiling, and floor to chop, round-up, and round-down.
On exact half-way ties, it picks the neighbor with an even final digit.

### Binary32 Arithmetic

The `fp32/arithmetic.py` module reads `0x`-prefixed 8-digit hex inputs directly as raw bits.
It converts decimal operands to binary32 with round-to-nearest ties-to-even.
Both `add_bits` and `mul_bits` apply IEEE 754 NaN, infinity, and signed-zero rules first.
For finite addition, `add_bits` shifts significands to the smaller exponent so alignment drops zero bits.
For finite multiplication, `mul_bits` multiplies integer significands and rounds the exact product.

## 3. Verification and Test Suite

The `tests` package verifies behavior against Python `struct` and `Decimal.quantize` oracles.

| Test File | Scope | Oracle |
| --- | --- | --- |
| `tests/test_processor.py` | Encoding, decoding, subnormals, overflow, and faults | `struct.unpack` |
| `tests/test_rounding.py` | Base-2 and base-10 modes, ties, carries, and `-0` | `decimal.Decimal.quantize` |
| `tests/test_arithmetic.py` | NaNs, infinities, cancellation, and subnormal products | `struct.pack` and `struct.unpack` |

Run `python -m unittest discover -s tests -v` to execute the full test suite.

## 4. Test Cases and Screenshots

Each table below records a verified test case and links its output screenshot.

### 4.1 Conversion (Round to Nearest)

Cases `C01` to `C16` test normal values, subnormals, boundaries, special values, and invalid input.

| ID | Input | Expected Hex | Screenshot |
| --- | --- | --- | --- |
| C01 | -118.625 | 0xC2ED4000 | ![C01](screenshots/Conversion/C01.png) |
| C02 | 0.1 | 0x3DCCCCCD | ![C02](screenshots/Conversion/C02.png) |
| C03 | -0.1 | 0xBDCCCCCD | ![C03](screenshots/Conversion/C03.png) |
| C04 | 0 | 0x00000000 | ![C04](screenshots/Conversion/C04.png) |
| C05 | -0 | 0x80000000 | ![C05](screenshots/Conversion/C05.png) |
| C06 | 1e-40 | 0x000116C2 | ![C06](screenshots/Conversion/C06.png) |
| C07 | 1.1754943508222875e-38 | 0x00800000 | ![C07](screenshots/Conversion/C07.png) |
| C08 | 1.401298464324817e-45 | 0x00000001 | ![C08](screenshots/Conversion/C08.png) |
| C09 | 1e-46 | 0x00000000 | ![C09](screenshots/Conversion/C09.png) |
| C10 | 3.4028234663852886e38 | 0x7F7FFFFF | ![C10](screenshots/Conversion/C10.png) |
| C11 | 3.5e38 | 0x7F800000 | ![C11](screenshots/Conversion/C11.png) |
| C12 | inf | 0x7F800000 | ![C12](screenshots/Conversion/C12.png) |
| C13 | -inf | 0xFF800000 | ![C13](screenshots/Conversion/C13.png) |
| C14 | nan | 0x7FC00000 | ![C14](screenshots/Conversion/C14.png) |
| C15 | snan | 0x7F800001 | ![C15](screenshots/Conversion/C15.png) |
| C16 | abc | ERROR | ![C16](screenshots/Conversion/C16.png) |

### 4.2 Rounding

Cases `R01` to `R16` test decimal and binary inputs across all four rounding methods.

| ID | Input | Places | Chop | Up | Down | Even | Screenshot |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R01 | 3.14159 | 2 digits | 3.14 | 3.15 | 3.14 | 3.14 | ![R01](screenshots/Rounding/R01.png) |
| R02 | 3.14659 | 2 digits | 3.14 | 3.15 | 3.14 | 3.15 | ![R02](screenshots/Rounding/R02.png) |
| R03 | -3.14159 | 2 digits | -3.14 | -3.14 | -3.15 | -3.14 | ![R03](screenshots/Rounding/R03.png) |
| R04 | -3.14659 | 2 digits | -3.14 | -3.14 | -3.15 | -3.15 | ![R04](screenshots/Rounding/R04.png) |
| R05 | 2.345 | 2 digits | 2.34 | 2.35 | 2.34 | 2.34 | ![R05](screenshots/Rounding/R05.png) |
| R06 | 2.355 | 2 digits | 2.35 | 2.36 | 2.35 | 2.36 | ![R06](screenshots/Rounding/R06.png) |
| R07 | -2.345 | 2 digits | -2.34 | -2.34 | -2.35 | -2.34 | ![R07](screenshots/Rounding/R07.png) |
| R08 | -2.355 | 2 digits | -2.35 | -2.35 | -2.36 | -2.36 | ![R08](screenshots/Rounding/R08.png) |
| R09 | 10.10110 | 3 bits | 10.101 | 10.110 | 10.101 | 10.110 | ![R09](screenshots/Rounding/R09.png) |
| R10 | -101.1010 | 2 bits | -101.10 | -101.10 | -101.11 | -101.10 | ![R10](screenshots/Rounding/R10.png) |
| R11 | 1.0110 | 2 bits | 1.01 | 1.10 | 1.01 | 1.10 | ![R11](screenshots/Rounding/R11.png) |
| R12 | 1.0010 | 2 bits | 1.00 | 1.01 | 1.00 | 1.00 | ![R12](screenshots/Rounding/R12.png) |
| R13 | 9.999 | 2 digits | 9.99 | 10.00 | 9.99 | 10.00 | ![R13](screenshots/Rounding/R13.png) |
| R14 | 111.111 | 2 bits | 111.11 | 1000.00 | 111.11 | 1000.00 | ![R14](screenshots/Rounding/R14.png) |
| R15 | 7.5 | 0 digits | 7 | 8 | 7 | 8 | ![R15](screenshots/Rounding/R15.png) |
| R16 | 0.0 | 2 digits | 0.00 | 0.00 | 0.00 | 0.00 | ![R16](screenshots/Rounding/R16.png) |

### 4.3 Arithmetic: Addition

Cases `A01` to `A12` test addition in round-to-nearest ties-to-even across normal and special cases.

| ID | Operand A | Operand B | Expected Hex | Screenshot |
| --- | --- | --- | --- | --- |
| A01 | 1.5 | 2.25 | 0x40700000 | ![A01](screenshots/Arithmetic/A01.png) |
| A02 | -5.5 | 2 | 0xC0600000 | ![A02](screenshots/Arithmetic/A02.png) |
| A03 | 0.1 | 0.2 | 0x3E99999A | ![A03](screenshots/Arithmetic/A03.png) |
| A04 | 0x3F800000 | 0x33800000 | 0x3F800000 | ![A04](screenshots/Arithmetic/A04.png) |
| A05 | 1 | 0x00000001 | 0x3F800000 | ![A05](screenshots/Arithmetic/A05.png) |
| A06 | 0x007FFFFF | 0x00000001 | 0x00800000 | ![A06](screenshots/Arithmetic/A06.png) |
| A07 | 0x7F7FFFFF | 0x7F7FFFFF | 0x7F800000 | ![A07](screenshots/Arithmetic/A07.png) |
| A08 | 1 | -1 | 0x00000000 | ![A08](screenshots/Arithmetic/A08.png) |
| A09 | inf | -inf | 0x7FC00000 | ![A09](screenshots/Arithmetic/A09.png) |
| A10 | inf | 3 | 0x7F800000 | ![A10](screenshots/Arithmetic/A10.png) |
| A11 | inf | 1 | 0x7F800000 | ![A11](screenshots/Arithmetic/A11.png) |
| A12 | nan | 1 | 0x7FC00000 | ![A12](screenshots/Arithmetic/A12.png) |

### 4.4 Arithmetic: Multiplication

Cases `M01` to `M10` test multiplication in round-to-nearest ties-to-even across normal and special cases.

| ID | Operand A | Operand B | Expected Hex | Screenshot |
| --- | --- | --- | --- | --- |
| M01 | -2.5 | 3 | 0xC0F00000 | ![M01](screenshots/Arithmetic/M01.png) |
| M02 | 1.5 | 1.5 | 0x40100000 | ![M02](screenshots/Arithmetic/M02.png) |
| M03 | 0.1 | 0.2 | 0x3CA3D70B | ![M03](screenshots/Arithmetic/M03.png) |
| M04 | 0x00000001 | 0.5 | 0x00000000 | ![M04](screenshots/Arithmetic/M04.png) |
| M05 | 0x00800000 | 0.5 | 0x00400000 | ![M05](screenshots/Arithmetic/M05.png) |
| M06 | 0x7F7FFFFF | 2 | 0x7F800000 | ![M06](screenshots/Arithmetic/M06.png) |
| M07 | -0 | 3 | 0x80000000 | ![M07](screenshots/Arithmetic/M07.png) |
| M08 | 0 | inf | 0x7FC00000 | ![M08](screenshots/Arithmetic/M08.png) |
| M09 | -inf | -2 | 0x7F800000 | ![M09](screenshots/Arithmetic/M09.png) |
| M10 | 0x7FC12345 | 2 | 0x7FC12345 | ![M10](screenshots/Arithmetic/M10.png) |

## 5. Observations

1. Decimals such as `0.1` and `0.2` lack exact binary32 representations, which explains `A03` and `M03`.
2. Exact integer alignment drops zero bits, so `A04` and `A05` resolve ties and sticky bits accurately.
3. Subnormal operations transition cleanly across the subnormal-to-normal boundary in `C07`, `A06`, and `M05`.
4. Special cases follow IEEE 754 rules. `M10` keeps the qNaN payload, and `A09` and `M08` return qNaN.
