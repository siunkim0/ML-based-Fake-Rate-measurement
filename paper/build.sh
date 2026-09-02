#!/bin/bash
# pdflatex -> bibtex -> pdflatex x2, then report anything unresolved.
set -e
cd "$(dirname "$0")"
J=neural_fake_factor
pdflatex -interaction=nonstopmode -halt-on-error $J.tex > /dev/null
bibtex $J > /dev/null || true
pdflatex -interaction=nonstopmode -halt-on-error $J.tex > /dev/null
pdflatex -interaction=nonstopmode -halt-on-error $J.tex > /dev/null
echo "--- unresolved references and citations ---"
grep -E "Warning.*(Citation|Reference|undefined)" $J.log || echo "none"
echo "--- missing figures ---"
grep -E "File .* not found|Missing" $J.log || echo "none"
echo "--- pages ---"
grep -oE "Output written .* \([0-9]+ pages" $J.log || true
