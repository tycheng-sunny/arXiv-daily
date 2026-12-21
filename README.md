# PDF output
Unlike the main branch, which displays content directly on a website and can be accessed on both mobile and desktop/laptop devices, this code generates a PDF file for reading daily astro-ph papers from arXiv (and for printing). Users can specify the number of papers to retrieve, and the code extracts the following information from the arXiv website for each paper: (1) title, (2) authors (up to 5), (3) abstract (preserving LaTeX formatting), and (4) arXiv link. 

## Requirements
- Python package: arxiv==2.3.2, reportlab, pylatexenc, matplotlib
- In the code, one can tune everything in the CONFIG block for choosing different arXiv categories, different max numbers. 
