# Execution guide: Phase 0 (environment, smoke, memory and gate)

Execution order of the plan's Phase 0 items, with the exact commands. All the work goes inside Ubuntu in WSL2, on the Linux filesystem (never on /mnt/c: it is much slower).

## 1. WSL2 and the card

In PowerShell as administrator:

```
wsl --install -d Ubuntu-24.04
```

Restart, open Ubuntu and create the user. The NVIDIA driver is installed only on the Windows side (the normal one, up to date); inside WSL no Linux driver is installed.

Verification (Phase 0 item 1):

```
nvidia-smi
```

It has to show the RTX 4070 Ti Super with 16 GB. And in Python, below, `torch.cuda.is_available()` as true.

## 2. Repo and environment (Phase 0 item 2)

```
sudo apt update && sudo apt install -y python3.12-venv git
mkdir -p ~/jlens && cd ~/jlens
python3 -m venv .venv && source .venv/bin/activate
pip install --upgrade pip
pip install torch --index-url https://download.pytorch.org/whl/cu124
pip install transformers accelerate huggingface_hub
git clone https://github.com/anthropics/jacobian-lens
```

The official repo is used in editable mode if it ships packaging (`pip install -e jacobian-lens`); if it does not, its folder is added to the project's PYTHONPATH. Note the versions in `environment.txt`:

```
pip freeze > environment.txt
nvidia-smi >> environment.txt
```

## 3. Access to Gemma (step before the smoke test)

Gemma 3 is behind license acceptance on Hugging Face: you have to go to the model's page (google/gemma-3-4b-it), accept the terms with your own account and afterwards:

```
huggingface-cli login
```

Without this step, the first candidate's download fails on permissions, not on code.

## 4. Smoke script (item 2: it loads the first candidate, Gemma 3 4B)

```python
import torch
from transformers import AutoProcessor, Gemma3ForConditionalGeneration

model_id = "google/gemma-3-4b-it"
model = Gemma3ForConditionalGeneration.from_pretrained(
    model_id, dtype=torch.bfloat16, device_map="cuda"
)
processor = AutoProcessor.from_pretrained(model_id)

messages = [{"role": "user", "content": [{"type": "text", "text": "List three primary colors."}]}]
inputs = processor.apply_chat_template(
    messages, add_generation_prompt=True, tokenize=True,
    return_dict=True, return_tensors="pt",
).to("cuda")
out = model.generate(**inputs, max_new_tokens=20)
print(processor.decode(out[0][inputs["input_ids"].shape[-1]:]))
print("memoria pico GB:", torch.cuda.max_memory_allocated() / 1e9)
```

It has to generate coherent text and finish without error. If loading Gemma 3 gives module problems on the first day, the exact error is noted and work continues with the second candidate (Qwen3.5-4B, standard loading with AutoModelForCausalLM) so as not to lose the afternoon: the gate decides with data, not with loyalty to a candidate.

## 5. Run registry (Phase 0 item 3)

```
mkdir -p ~/jlens/runs
```

Each run creates a `runs/YYYY-MM-DD-name/` folder with its configuration, seed, exact model and outputs. This guide's test run serves as the first entry.

## 6. Memory test (Phase 0 item 4)

The test uses the real procedure, not an approximation: with the smoke model already loaded, run the lens fit with the official library's fitting function on a handful of prompts, at the sequence length the true fit will use, with the optimizer and the backward pass included, and register `torch.cuda.max_memory_allocated()`. Afterwards, run a real ablation (one prompt with the ablation hook active) and register that peak too. A loose pass with one prompt does not serve as a test: the real fit adds optimizer states, activations and CUDA-reserved memory. Plan target: weights plus full fit below 13 GB.

## 7. Materials and gate (Phase 0 items 5 and 6)

The materials are already written: `set-desarrollo-puerta.md` in this same materials folder. The gate runs that set against each candidate that passed the memory test, in the order Gemma 3 4B, Qwen3.5-4B, Qwen3.5-2B, and stops at the first that passes the five checks. The gate harness (assembling the prompts according to the set's assembly section, reading logits at the decision position, scoring by content) is the project's first own code: it is worth writing it with the same structure that Phase 3 later uses, so as not to throw it away.
