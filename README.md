<div align="center">
  <h1 align="center">CSARCH2-Case-Project-2</h1>
  <p>CSARCH2 Case Project 2, Machine 2: Binary 32-Bit Floating-Point Machine.</p>
  <p>This web application implements IEEE 754 binary32 conversion, positional rounding, and arithmetic.</p>

  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.12-3776AB?style=flat-square&logo=python&logoColor=white" alt="Python 3.12" /></a>
  <a href="https://nicegui.io/"><img src="https://img.shields.io/badge/NiceGUI-Web_UI-5898D4?style=flat-square" alt="NiceGUI" /></a>
  <a href="https://www.docker.com/"><img src="https://img.shields.io/badge/Docker-Container-2496ED?style=flat-square&logo=docker&logoColor=white" alt="Docker" /></a>
  <a href="https://github.com/features/actions"><img src="https://img.shields.io/badge/GitHub_Actions-CI%2FCD-2088FF?style=flat-square&logo=githubactions&logoColor=white" alt="GitHub Actions" /></a>
  <a href="https://render.com/"><img src="https://img.shields.io/badge/Render-Deployed-46E3B7?style=flat-square&logo=render&logoColor=black" alt="Render" /></a>
</div>

---

## Group 2 Members

- **Jan Aviel Tacubao**
- **Evan Riley Calupig**
- **Gabriel Jeremy Enciso**
- **Kyle Adrian Bibon**

---

## Links

| Deliverable | Location | Status |
| :--- | :--- | :--- |
| **Live web application** | [https://binary32-machine.onrender.com/](https://binary32-machine.onrender.com/) | ![Ready](https://img.shields.io/badge/Status-Ready-success?style=flat-square) |
| **Video walkthrough (5 to 8 minutes)** | [[YOUTUBE_URL_HERE](https://youtu.be/HJLugz74UyQ)](https://youtu.be/HJLugz74UyQ) | ![Ready](https://img.shields.io/badge/Status-Ready-success?style=flat-square) |
| **Technical analysis write-up** | [docs/ANALYSIS.md](docs/ANALYSIS.md) | ![Ready](https://img.shields.io/badge/Status-Ready-success?style=flat-square) |
| **Test screenshots** | [docs/screenshots/](docs/screenshots/) | ![Ready](https://img.shields.io/badge/Status-Ready-success?style=flat-square) |
| **Deployment guide** | [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) | ![Ready](https://img.shields.io/badge/Status-Ready-success?style=flat-square) |
| **Project specification** | [docs/SPECS.md](docs/SPECS.md) | ![Reference](https://img.shields.io/badge/Status-Reference-blue?style=flat-square) |

---

## Application Overview

1. **Decimal to binary32 converter**: Converts decimal numbers and special values to spaced binary and hexadecimal.
2. **Rounding module**: Rounds decimal or binary numbers to `n` fractional digits with four methods.
3. **Arithmetic module**: Adds or multiplies decimal or hexadecimal operands with step-by-step output.

---

## Project Structure

| Path | Purpose |
| :--- | :--- |
| `main.py` | Configures the NiceGUI server and renders the three tabs. |
| `fp32/processor.py` | Parses numbers, classifies bit patterns, and rounds values to binary32. |
| `fp32/rounding.py` | Rounds decimal and binary positional numbers to `n` fractional places. |
| `fp32/arithmetic.py` | Computes binary32 addition and multiplication with exact integer alignment. |
| `views/` | Builds the web interface cards, inputs, tables, and step lists. |
| `tests/` | Verifies conversion, rounding, and arithmetic edge cases. |
| `docs/` | Stores specifications, analysis, deployment guide, and screenshots. |
| `Dockerfile` | Packages the application into a Python 3.12 container image. |
| `.github/workflows/cd.yml` | Builds the container image and deploys it to Render. |

---

## Local Installation

### 1. Create a Virtual Environment

1. Open a terminal in the repository root directory.
2. Create the Python virtual environment:

```bash
python3 -m venv venv
```

3. If you use Linux or macOS, activate the environment:

```bash
source venv/bin/activate
```

4. If you use Windows, activate the environment:

```powershell
.\venv\Scripts\activate
```

### 2. Install Dependencies

1. Install the required Python packages:

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

1. Copy `.env.example` to `.env`:

```bash
cp .env.example .env
```

2. Keep the default values in `.env` for local execution.

### 4. Start the Application

1. Run the server:

```bash
python main.py
```

2. Open [`http://localhost:8080`](http://localhost:8080) in a web browser.

---

## Tests

1. Activate the virtual environment.
2. Run the test suite from the repository root directory:

```bash
python -m unittest discover -s tests
```

3. Add the `-v` flag to view each test case result:

```bash
python -m unittest discover -s tests -v
```
