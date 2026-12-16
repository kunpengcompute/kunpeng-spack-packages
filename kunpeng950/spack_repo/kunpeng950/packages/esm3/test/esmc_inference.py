"""ESMC smoke test: tokenizer + transformer forward pass on CPU.

Uses a randomly initialized (architecture-only) ESMC model, so no model
weights are downloaded from huggingface.co (unreachable on this cluster).
"""

import os
import sys

import torch

from esm.models.esmc import ESMC
from esm.tokenization.sequence_tokenizer import EsmSequenceTokenizer

SEQUENCE = (
    "MVLSPADKTNVKAAWGKVGAHAGEYGAEALERMFLSFPTTKTYFPHFDLSHGSAQVKGHGKK"
    "VADALTNAVAHVDDMPNALSALSDLHAHKLRVDPVNFKLLSHCLLVTLAAHLPAEFTPAVHA"
    "SLDKFLASVSTVLTSKYR"
)


def main():
    torch.manual_seed(42)
    tokenizer = EsmSequenceTokenizer()
    tokens = tokenizer.encode(SEQUENCE, add_special_tokens=True)
    print("sequence length:", len(SEQUENCE))
    print("tokens:", len(tokens), tokens[:8], "...")

    model = ESMC(d_model=128, n_heads=4, n_layers=2, tokenizer=tokenizer)
    model.eval()
    n_params = sum(p.numel() for p in model.parameters())
    print(f"ESMC params: {n_params / 1e6:.2f}M (random init, d_model=128)")

    x = torch.tensor([tokens])
    with torch.no_grad():
        out = model(x)

    L = x.shape[1]
    assert out.sequence_logits.shape == (1, L, 64), out.sequence_logits.shape
    assert out.embeddings.shape == (1, L, 128), out.embeddings.shape
    assert torch.isfinite(out.sequence_logits).all(), "non-finite logits"
    assert torch.isfinite(out.embeddings).all(), "non-finite embeddings"

    print("sequence_logits[0, 1, :5] =", out.sequence_logits[0, 1, :5].tolist())
    print(
        "ESMC forward OK: sequence_logits",
        tuple(out.sequence_logits.shape),
        "embeddings",
        tuple(out.embeddings.shape),
    )


if __name__ == "__main__":
    main()
    # KML libklapack_full registers a memory-pool destructor that runs
    # *after* CPython has dlclose()d extension modules; the destructor
    # then calls into unmapped code and segfaults (exit-only, all
    # results are already computed and printed). Skip interpreter
    # teardown entirely.
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(0)
