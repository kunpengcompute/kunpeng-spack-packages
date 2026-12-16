"""ESM3 smoke test: multimodal forward pass with sequence-only input.

Builds a randomly initialized (architecture-only) ESM3 model with all
tokenizers constructed from bundled data (no network access needed) and
runs a forward pass passing only sequence tokens; the remaining tracks
(structure/ss8/sasa/function) are filled with mask/pad defaults by
ESM3.forward itself, which is the documented sequence-only usage.
"""

import os
import sys

# Offline mode: esm.utils.constants.data_root() would otherwise call
# huggingface_hub.snapshot_download(); with INFRA_PROVIDER set it returns an
# empty root, and the (large, hub-hosted) residue-annotation CSV is only a
# cached_property that is never read for sequence-only input.
os.environ.setdefault("INFRA_PROVIDER", "local")

import torch

from esm.models.esm3 import ESM3
from esm.tokenization import get_esm3_model_tokenizers

SEQUENCE = (
    "MVLSPADKTNVKAAWGKVGAHAGEYGAEALERMFLSFPTTKTYFPHFDLSHGSAQVKGHGKK"
    "VADALTNAVAHVDDMPNALSALSDLHAHKLRVDPVNFKLLSHCLLVTLAAHLPAEFTPAVHA"
    "SLDKFLASVSTVLTSKYR"
)


def _raise(device):
    raise RuntimeError("structure modules are not exercised by this test")


def main():
    torch.manual_seed(42)
    tokenizers = get_esm3_model_tokenizers()
    print("tokenizers constructed:", sorted(vars(tokenizers)))

    model = ESM3(
        d_model=128,
        n_heads=4,
        v_heads=2,
        n_layers=2,
        structure_encoder_fn=_raise,
        structure_decoder_fn=_raise,
        function_decoder_fn=_raise,
        tokenizers=tokenizers,
    )
    model.eval()
    n_params = sum(p.numel() for p in model.parameters())
    print(f"ESM3 params: {n_params / 1e6:.2f}M (random init, d_model=128)")

    tokens = tokenizers.sequence.encode(SEQUENCE, add_special_tokens=True)
    x = torch.tensor([tokens])
    with torch.no_grad():
        out = model(sequence_tokens=x)

    L = x.shape[1]
    assert out.sequence_logits.shape == (1, L, 64), out.sequence_logits.shape
    assert out.secondary_structure_logits.shape == (1, L, 11), (
        out.secondary_structure_logits.shape
    )
    assert out.sasa_logits.shape == (1, L, 19), out.sasa_logits.shape
    assert out.embeddings.shape == (1, L, 128), out.embeddings.shape
    for name, tensor in vars(out).items():
        assert torch.isfinite(tensor).all(), f"non-finite {name}"

    print("sequence_logits[0, 1, :5] =", out.sequence_logits[0, 1, :5].tolist())
    print(
        "ESM3 forward OK: sequence_logits",
        tuple(out.sequence_logits.shape),
        "ss8_logits",
        tuple(out.secondary_structure_logits.shape),
        "sasa_logits",
        tuple(out.sasa_logits.shape),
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
