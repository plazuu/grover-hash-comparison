## How to Run
 
### 1. Clone or download the script
 
```bash
git clone https://github.com/yourusername/grover-hash-comparison.git
cd grover-hash-comparison
```
 
### 2. (Recommended) Create a virtual environment
 
```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```
 
### 3. Install dependencies
 
```bash
pip install -r requirements.txt
```
 
### 4. Run the script
 
```bash
python grover_comparison.py
```

## Output
 
### Terminal
A table printed to the console showing for each bit size:
- N (search space size)
- Grover's theoretical step count
- Classical average step count
- Speedup ratio
- Qiskit circuit success rate (for n ≤ 12)
### Chart
A file named `grover_comparison.png` saved in the working directory, containing two plots:
- Classical vs Grover's step count on a log scale
- Speedup ratio with Qiskit verification success rate overlay
### Post-Quantum Summary
A printed summary of SHA-256 and SHA3-256 preimage resistance under both classical and Grover attack scenarios.
 