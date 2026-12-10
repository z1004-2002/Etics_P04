# Rapport ETICS (LaTeX)

Rapport de projet annuel M2 EID2, plan : Introduction, Généralités, Méthodologie, Expérimentation et résultats,
Discussion, Conclusion.

## Compiler

**Dans VS Code** (extension LaTeX Workshop déjà installée) : ouvrir `main.tex`, puis `Ctrl+Alt+B` (ou l'icône
« Build LaTeX project » dans la barre latérale TeX). Le PDF s'ouvre dans un onglet grâce à la configuration du
dépôt (`.vscode/settings.json`).

**En ligne de commande** :

```bash
cd rapport
pdflatex -interaction=nonstopmode main.tex
pdflatex -interaction=nonstopmode main.tex   # deuxième passe : table des matières + renvois
```

## Arborescence

- `main.tex` — document racine (préambule, page de garde, assemblage des chapitres).
- `titlepage.tex` — page de garde (logos Sorbonne Paris Nord + EID2, palette ETICS).
- `resume.tex` — résumé (une page, avant la table des matières).
- `sections/*.tex` — un fichier par chapitre (introduction, généralités, architecture, méthodologie,
  expérimentation, discussion, conclusion).
- `bibliographie.tex` — références.
- `img/` — logos et schémas (architecture, modèles de données, graphiques de résultats).

Résultats réels intégrés (`etics evaluate --split test --confirm-test`). Il reste des `% TODO` bloqués sur des
éléments propres à la soutenance, pas au contenu technique : nom(s) des auteurs et date (`titlepage.tex`), et deux
points à valider avec l'encadrant (`introduction.tex`, `generalites.tex`) si besoin.

## Dépendances LaTeX

Les paquets manquants de l'installation TeX Live système ont été installés en **mode utilisateur** (sans `sudo`,
dans `~/texmf`) : `xcolor`, `titlesec`, `babel-french`, `csquotes`, `enumitem`, `booktabs`, `multirow`, `caption`,
`float`, `etoolbox`, `hyphen-french`, `collection-fontsrecommended`.

Optionnel, pour une installation plus propre et complète (corrige l'avertissement de coupure de mots français et
ajoute `latexmk`, utile pour d'autres projets LaTeX) :

```bash
sudo apt install texlive-latex-recommended texlive-latex-extra texlive-fonts-recommended \
  texlive-lang-french texlive-bibtex-extra biber latexmk
```

Ce n'est pas requis pour compiler ce rapport : la commande `pdflatex` seule (ci-dessus) suffit.
