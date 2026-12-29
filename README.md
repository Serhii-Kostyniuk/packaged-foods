# Packaged foods of Spain and Ukraine

`packaged-foods.tsv` is a list of 197,223 packaged food products with barcodes, sold in Spain and Ukraine. The Lifelog Motion app uses it to find a product by barcode or name without the internet.

Contains information from [Open Food Facts](https://world.openfoodfacts.org), made available under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/). This file is a derived database and is available under the same licence. Its individual contents are under the [Database Contents License](https://opendatacommons.org/licenses/dbcl/1-0/).

Columns, tab-separated, without a header: barcode, name, brand, kcal, protein, carbohydrate and fat per 100 g, package grams, serving grams, number of people who scanned the product. Lines are sorted by barcode.

`build.py` makes the file from the [Open Food Facts CSV export](https://world.openfoodfacts.org/data):

```bash
python3 -IB build.py en.openfoodfacts.org.products.csv.gz packaged-foods.tsv
```

People enter this data, so it can have mistakes. Compare it with the label.
