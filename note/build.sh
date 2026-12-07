#!/bin/bash
# Build the analysis note with the CMS tdr script (AN style) into note/build/template.pdf.
# tdr comes from the tdr/XXX-08-000 checkout and its utils submodule.
# Exits 1 on a LaTeX error or on an undefined reference or citation.
set -u
cd "$(dirname "$0")"
# main.tex (Overleaf) needs copies of the tdr class files here, and tdr reads these copies first.
for f in cms-tdr.cls ptdr-definitions.sty hepparticles.sty heppennames2.sty changepage.sty subdepth.sty pdfdraftcopy.sty cms_unsrt.bst BigDraft.pdf cms_draft_an.pdf; do
	cmp -s "$f" "tdr/XXX-08-000/utils/general/$f" || echo "note/$f differs from tdr/XXX-08-000/utils/general/$f: copy it here"
done
export PATH="$PWD/tdr/XXX-08-000/utils:$PATH"
out=$PWD/build/tdr
mkdir -p "$out"
tdr --style=an --temp_dir="$out" b template > build/tdr.out 2>&1 || { tail -30 build/tdr.out; exit 1; }

log=$out/template_temp.log
grep -q "^! " "$log" && { grep -A3 "^! " "$log"; exit 1; }
cp "$out/template_temp.pdf" build/template.pdf

# tdr wraps template.tex in a skeleton; shift its line numbers back to template.tex.
# The 16pt overfull box at \maketitle comes from the AN class: the stock XXX-08-000 template has it too.
offset=$(grep -n "BEGIN EDITABLE REGION" "$out/template_temp.tex" | cut -d: -f1)
title=$(grep -n "^\\\\maketitle" template.tex | cut -d: -f1)
pages=$(grep -oE "Output written on .*\(([0-9]+) pages" "$log" | grep -oE "[0-9]+ pages")
echo "build/template.pdf: ${pages:-?}"
grep -oE "^Overfull \\\\hbox \([0-9.]+pt too wide\) in paragraph at lines [0-9]+" "$log" |
	awk -v o="$offset" -v t="$title" '{n=$NF-o-1} n!=t {sub(/lines [0-9]+$/, "template.tex line " n); print}'
grep -E "^Warning--" "$out/template_temp.blg"
undef=$(grep -E "(Reference|Citation) .* undefined" "$log" | sort -u)
[ -n "$undef" ] && { echo "$undef"; exit 1; }
exit 0
