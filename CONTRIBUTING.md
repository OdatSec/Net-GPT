# Contributing to Net-GPT

Thank you for your interest in contributing to Net-GPT! This project is a research artifact accompanying the paper published at IEEE/ACM SEC 2023. We welcome contributions that improve reproducibility, extend experiments, or strengthen defenses.

---

## 🤝 How to Contribute

### Reporting Bugs
- Open a [GitHub Issue](https://github.com/OdatSec/Net-GPT/issues) with a clear title and description
- Include steps to reproduce, expected behavior, and actual behavior
- Include your Python version, GPU model, and OS

### Suggesting Enhancements
- Open an issue tagged `enhancement`
- Describe the improvement and its expected impact
- Reference relevant sections of the paper if applicable

### Pull Requests

1. **Fork** the repository
2. **Create a feature branch** from `main`:
   ```bash
   git checkout -b feature/your-feature-name
   ```
3. **Make your changes** following the code style guidelines below
4. **Test your changes** thoroughly
5. **Submit a pull request** with a clear description

---

## 📐 Code Style

- **Python**: Follow [PEP 8](https://peps.python.org/pep-0008/) with a 100-character line limit
- **Docstrings**: Use Google-style docstrings for all public functions
- **Type hints**: Include type annotations for function signatures
- **Naming**: Use `snake_case` for functions/variables, `PascalCase` for classes

---

## 🔬 Areas of Interest

We particularly welcome contributions in:

| Area | Description |
|---|---|
| **Defense mechanisms** | Countermeasures against LLM-based MITM attacks |
| **Protocol support** | Extending beyond TCP to UDP, MAVLink, etc. |
| **Model exploration** | Fine-tuning additional LLM architectures |
| **Edge optimization** | Quantization and inference optimization |
| **Evaluation metrics** | Additional accuracy and robustness metrics |

---

## ⚠️ Ethics Reminder

All contributions must comply with the [Security Policy](SECURITY.md). Do not submit code intended for use against real systems, live airspace, or unauthorized targets. Research-only contributions are welcome and encouraged.

---

## 📜 License

By contributing, you agree that your contributions will be licensed under the [MIT License](LICENSE).
