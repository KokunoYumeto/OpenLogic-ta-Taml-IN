# கணங்கள், தருக்கம், கணக்கீடு
# Makefile

# YOU DO NOT HAVE TO USE THIS MAKEFILE
# Just run latexmk -r ../../latexmkrc on whichever tex file you want to compile

.PHONY: FORCE_MAKE all print clean

all: slc-screen-ta.pdf slc-print-ta.pdf slc-print-cover-ta.pdf index.html

print: slc-print-ta.pdf slc-print-cover-ta.pdf

# the cover reads the number of pages of the print version
slc-print-cover-ta.pdf: slc-print-ta.pdf

%-ta.pdf: %.tex FORCE_MAKE
	latexmk -r ../../latexmkrc $<

# the page of the book on builds.openlogicproject.org, made from README.md
index.html: README.md ../../../../misc/index-template.html slc-screen-ta.pdf
	convert slc-screen-ta.pdf[0] slc.png
	pandoc --template ../../../../misc/index-template.html -f markdown -t html -o index.html README.md

clean:
	latexmk -r ../../latexmkrc -c slc-screen.tex slc-print.tex slc-print-cover.tex
