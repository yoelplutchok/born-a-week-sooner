# Born a week sooner

Five charts from 57 years of U.S. birth certificates.

Live page: https://yoelplutchok.github.io/born-a-week-sooner/

1. Births by week of pregnancy, 1969 to 2024. Week 40 was the most common week until 1994. Since 1995 it has been week 39.
2. Births by age of the mother, 1968 to 2024.
3. Twins and triplets, 1971 to 2024.
4. Average weight at birth, 1968 to 2024.
5. Survival to the first birthday by weight at birth, 1983 to 2023.

- `index.html` is the page.
- `images/` holds every chart as a picture in four shapes. `video/` holds 15-second videos of the two one-line-per-year charts.
- `build/` holds the scripts: `prep_data.py` and `prep_more.py` make the two data files from the harmonized files, `charts.py` draws the pictures and video frames, `make_site.py` writes the page.

Data: NCHS birth certificate files, from the U.S. Harmonized Vital Statistics Microdata, https://doi.org/10.5281/zenodo.20326150 (code: https://github.com/yoelplutchok/vital-statistics-harmonization).

Chart and dataset by Yoel Plutchok. Free to share with credit (CC BY 4.0).
