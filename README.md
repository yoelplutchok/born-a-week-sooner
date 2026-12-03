# U.S. Harmonized Vital Statistics Microdata: what the data shows

A page that presents the dataset, ten charts made from it, and more questions it can answer.

Live page: https://yoelplutchok.github.io/born-a-week-sooner/

1. Births by week of pregnancy, 1969 to 2024. Week 40 was the most common week until 1994. Since 1995 it has been week 39.
2. The days babies are not born: every day of the year against a normal day, 1969 to 1988.
3. Boys per 100 girls by week of pregnancy.
4. Births by age of the mother, 1968 to 2024.
5. Mother's age by father's age, 1975 and 2024.
6. Twins and triplets, 1971 to 2024.
7. Twins by age of the mother, 1971 to 2024.
8. Average weight at birth, 1968 to 2024.
9. Survival to the first birthday by weight at birth, 1983 to 2023.
10. Survival by week of pregnancy and weight at birth, 1983-85 and 2021-23.

- `index.html` is the page.
- `images/` holds every chart as a picture in four shapes. `video/` holds 15-second videos of the two one-line-per-year charts.
- `build/` holds the scripts: `prep_data.py`, `prep_more.py` and `prep_extra.py` make the three data files from the harmonized files, `charts.py` and `charts2.py` draw the pictures and video frames, `make_site.py` writes the page.

Data: NCHS birth certificate files, from the U.S. Harmonized Vital Statistics Microdata, https://doi.org/10.5281/zenodo.20326150 (code: https://github.com/yoelplutchok/vital-statistics-harmonization).

Chart and dataset by Yoel Plutchok. Free to share with credit (CC BY 4.0).
