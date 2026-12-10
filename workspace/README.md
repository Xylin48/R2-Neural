# R2-Neural persistent engineering workspace

This directory is the project-controlled workspace, independent of an assistant's temporary execution environment and R2's installed model cache. Scripts, candidate manifests, and reviewed experiment reports belong in Git. Downloaded files belong under `workspace/artifacts/<candidate>/<revision>/` in a checkout.

## Acquire model artifacts

From the repository root, with Python 3 and outbound HTTPS access:

```sh
python workspace/acquire.py list
python workspace/acquire.py fetch tinystories-8m
python workspace/acquire.py verify tinystories-8m
python workspace/acquire.py fetch smollm2-135m
python workspace/acquire.py verify smollm2-135m
```

The manifest pins upstream commits, lists exact files, and records published SHA-256 weight hashes. Acquisition does not execute models or install packages. Successful acquisition writes a local receipt with file sizes and hashes; verification independently hashes the files again. Partial downloads are not completion. Existing mismatched files are replaced only after a new download passes its checks. Do not load TinyStories pickle checkpoints with arbitrary pickle deserialization; use a reviewed weights-only loader and compatible PyTorch version. SmolLM2 has safetensors weights.

The published weight hashes and pinned tree listings have been checked against:
- https://huggingface.co/roneneldan/TinyStories-8M/blob/8612e3b15c66ffa94eaa6ee0de5c96edd2d630af/pytorch_model.bin
- https://huggingface.co/roneneldan/TinyStories-8M/tree/8612e3b15c66ffa94eaa6ee0de5c96edd2d630af
- https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/blob/83212e1e2b3cfd6958f3707877bb878945dea8ee/model.safetensors
- https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct/tree/83212e1e2b3cfd6958f3707877bb878945dea8ee

The first published weight file is 112 MB; the second is 269 MB. Both exceed the normal GitHub 100 MiB per-file Git limit. Actual binary storage in the remote project would require Git LFS or another authorized artifact store, sufficient quota and license review. The GitHub connector currently exposes ordinary text/blob operations, not LFS uploads. This workspace uses reproducible pinned downloads rather than claiming a remote binary mirror already exists. No automatic external service, billing, or publication is configured.

A cloned repository has the workspace structure, not the ignored artifacts. Run fetch in a network-enabled development checkout. The repository is public: never commit real R2 memories, recordings or credentials. Preserve portable test fixtures and reviewed non-personal results. Local artifacts are retained across sessions only when that checkout persists. Do not treat a temporary sandbox as persistent.

Initial acquisition status: blocked in current chat container by network resolution/download failure. No pretrained execution yet. These two models are provisional research candidates, not final choices.


## Portable split-file mirror (ordinary Git, no LFS required)

The creator proposed the same approach as splitting large files for FAT32:
store the actual model as ordered small binary pieces and reconstruct the
original file before loading. `mirror.py` implements this for the entire
verified model snapshot (weights, configuration, tokenizer and other
manifest-listed files). It does not change the model format or weights.

After acquisition, and **after reviewing upstream redistribution terms**
for all files, use:

```sh
python workspace/mirror.py pack tinystories-8m
python workspace/mirror.py verify tinystories-8m
# In an ordinary authenticated checkout, commit the completed directory
# workspace/mirror/tinystories-8m/<revision>/ if redistribution is permitted.
# In another checkout, with that mirror present:
python workspace/mirror.py restore tinystories-8m
python workspace/acquire.py verify tinystories-8m
```

The default part size is 8 MiB; each part is binary, with a deterministic
name and independent SHA-256. The mirror manifest preserves original
filenames, ordering, sizes, and complete-file hashes. Restoration checks
the original pinned weight digest from models.json as well as the part
hashes. Ancillary file hashes attest to the acquired snapshot, not
independently published upstream digests. Staging avoids publishing an
incomplete reconstructed directory. An existing cache is never silently
overwritten by the restore operation. This initial implementation assumes
a single writer and does not establish crash-durable storage or concurrent
writer support.

A split Git mirror is possible without LFS, but stores the full byte
volume in ordinary Git history. Confirm repository size, transfer limits
and licensing before committing real binary parts. The current connector
can create base64-encoded Git blobs; its maximum practical payload size and
binary commit path have not been tested. Splitting does not itself supply
bytes from a network-inaccessible source. No real weight mirror exists
yet; the network download is still the missing prerequisite.

Tests: `cd workspace && python -m unittest -v test_mirror`.
Eight synthetic cases passed, including a full 8 MiB part and a final
17-byte part. No model inference or real checkpoint test was performed.
