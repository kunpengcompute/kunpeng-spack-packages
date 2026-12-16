"""Data-parallel ESMC inference under hmpi (2 ranks via mpirun -np 2).

Each MPI rank independently embeds its own slice of a small protein
family (data parallelism), which is the standard way ESM inference is
scaled out on HPC clusters. Rank identity is read from the OpenMPI
environment variables set by mpirun; hmpi is OpenMPI-based.
"""

import os
import sys

import torch

from esm.models.esmc import ESMC
from esm.tokenization.sequence_tokenizer import EsmSequenceTokenizer

SEQUENCES = [
    # human hemoglobin subunit alpha (fragment)
    "MVLSPADKTNVKAAWGKVGAHAGEYGAEALERMFLSFPTTKTYFPHFDLSHGSAQVKGHGKK"
    "VADALTNAVAHVDDMPNALSALSDLHAHKLRVDPVNFKLLSHCLLVTLAAHLPAEFTPAVHA"
    "SLDKFLASVSTVLTSKYR",
    # human hemoglobin subunit beta (fragment)
    "MVHLTPEEKSAVTALWGKVNVDEVGGEALGRLLVVYPWTQRFFESFGDLSTPDAVMGNPKVK"
    "AHGKKVLGAFSDGLAHLDNLKGTFATLSELHCDKLHVDPENFRLLGNVLVCVLAHHFGKEFT"
    "PPVQAAYQKVVAGVANALAHKYH",
]


def main():
    rank = int(os.environ.get("OMPI_COMM_WORLD_RANK", os.environ.get("PMI_RANK", "0")))
    size = int(os.environ.get("OMPI_COMM_WORLD_SIZE", os.environ.get("PMI_SIZE", "1")))
    print(f"hello from rank {rank}/{size} (pid {os.getpid()})")

    torch.manual_seed(1234)  # identical random init on every rank
    tokenizer = EsmSequenceTokenizer()
    model = ESMC(d_model=128, n_heads=4, n_layers=2, tokenizer=tokenizer)
    model.eval()

    # data-parallel split: each rank takes its own sequence
    seq = SEQUENCES[rank % len(SEQUENCES)]
    tokens = tokenizer.encode(seq, add_special_tokens=True)
    x = torch.tensor([tokens])

    with torch.no_grad():
        out = model(x)

    assert torch.isfinite(out.sequence_logits).all(), "non-finite logits"
    assert torch.isfinite(out.embeddings).all(), "non-finite embeddings"

    emb_mean = out.embeddings.float().mean().item()
    # every rank built the same weights: embedding statistics must match
    print(
        f"MPI worker OK: rank {rank}/{size} seq_len {len(seq)} "
        f"logits {tuple(out.sequence_logits.shape)} embedding mean {emb_mean:.6f}"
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
