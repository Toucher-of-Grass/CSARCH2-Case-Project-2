# CSARCH2 Term 1, AY 2026-2027
## Simulation Project
### Case Project #2: Computing Machine

---

## Machine 1, 2, 3, 4, 5 (Data type machine)

### General Directions:
* **Application platform:** Web-based application with a Graphical User Interface (GUI).
* **Programming languages:** Any programming language of your choice.
* **Application repository:** GitHub (must contain the source code and analysis write-up). Ensure the repository is set to public or that the instructor is granted access.

### Required Outputs (All stored in the GitHub repository):
* **a.) Screenshots:** Capture the program output for all possible test cases covering the specifications (normal cases, special cases, edge cases, different inputs, etc.).
* **b.) Video Walkthrough:** A 5 to 8-minute video demonstrating the system on YouTube. Include the link in the GitHub `README.md`. Ensure both the GitHub repository and the YouTube video are accessible. The video must:
  * Prove that the program is functioning correctly.
  * Show all test cases covering the specifications (normal, special cases, different inputs, etc.).
* **c.) Source Code:** Complete and well-commented source code.
* **d.) Deployment Link:** Include the live website deployment link in the "About" / "Website" section of the GitHub repository.
* **e.) Project Demo:** A live project demo may be required if needed. This can be conducted face-to-face or via Zoom.

---

### Machine 2: Binary 32-bit Floating-Point Machine
**Process:** IEEE 754 binary single-precision operations.

1. **Convert decimal to binary single-precision**
   * **a.** Input: A decimal number.
   * **b.** Output: The IEEE 754 single-precision representation (including special cases like NaN, Infinity, etc.) in:
     * **i)** Binary with proper spacing
     * **ii)** Hexadecimal
2. **Demonstrate rounding methods**
   * **a.** Input: A number in either decimal or binary format.
   * **b.** Input: The target number of digits (or bits) for rounding.
   * **c.** Output: The rounded results using all four methods: chopping (truncation), round-up, round-down, and round-to-nearest ties-to-even.
3. **Perform arithmetic operations (addition and multiplication) using rounding method**
   * **a.** Input: Operands in either decimal or IEEE hexadecimal format.
   * **b.** Input: The type of operation (addition or multiplication).
   * **c.** Output: The step-by-step solution and final result (including special cases) in:
     * **i)** Binary with proper spacing.
     * **ii)** Hexadecimal.
     * **iii)** Decimal.
