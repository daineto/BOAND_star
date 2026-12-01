# BOAND* journal manuscript

[main.tex](main.tex) assembles the manuscript in JAIR review format. Each
section and the reproducibility appendix have their own outline file in
[sections/](sections/). The [research plan](../../docs/journal/research-plan.md)
describes the work behind the outline.

To build it, copy the following files from the `JAIR_Example_Template`
directory of the JAIR Author Kit next to `main.tex`. Keep the kit files
unchanged. [JAIR formatting instructions and Author Kit](https://www.jair.org/index.php/jair/formatting)

- `jair.cls` and `acmart.cls`
- `acmauthoryear.bbx`, `acmauthoryear.cbx`, and `acmdatamodel.dbx` for citations

Run the following from this directory with a TeX distribution that includes
LaTeXmk.

```sh
latexmk -pdf -halt-on-error -outdir=build main.tex
```

The PDF is written to `build/main.pdf`. The kit files and build directory are
ignored by Git.
