import csv
import gzip
import re
import sys
from collections import Counter
from pathlib import Path

EMAIL = re.compile(r'\S+@\S+\.\w+')
COUNTRIES = {'en:spain', 'en:ukraine'}
NAME_LIMIT = 76
BRAND_LIMIT = 40
SMALLEST_TOLERANCE = 25
ENERGY_TOLERANCE = 0.2
KILOJOULES_PER_KILOCALORIE = 4.184
UNITS = {'g': 1, 'gr': 1, 'grs': 1, 'gramos': 1, 'kg': 1000, 'ml': 1, 'cl': 10, 'l': 1000, 'г': 1, 'кг': 1000, 'мл': 1, 'л': 1000}
AMOUNT = re.compile(rf"(?:(\d+)\s*[x×х*]\s*)?(\d+(?:[.,]\d+)?)\s*({'|'.join(sorted(UNITS, key=len, reverse=True))})\b")


def products(path):
    csv.field_size_limit(10 ** 9)
    with gzip.open(path, 'rt', encoding='utf-8', errors='replace', newline='') as file:
        reader = csv.reader(file, delimiter='\t', quoting=csv.QUOTE_NONE)
        header = next(reader)
        for row in reader:
            if len(row) == len(header):
                yield dict(zip(header, row))


def number(text):
    try:
        return float(text)
    except ValueError:
        return None


def barcode(text):
    code = f'0{text}' if len(text) == 12 else text
    if not re.fullmatch(r'\d{8}|\d{13}', code) or is_in_store(code):
        return None
    total = sum(int(digit) * (3 if index % 2 == 0 else 1) for index, digit in enumerate(reversed(code[:-1])))
    return code if (10 - total % 10) % 10 == int(code[-1]) else None


def is_in_store(code):
    return code.startswith('2') if len(code) == 13 else code[0] in '02'


def clean(text, limit):
    words = ' '.join(re.sub(r'[\x00-\x1f\x7f\ufffd]|&\w+;', ' ', text).split())
    return words[:limit].rsplit(' ', 1)[0] if len(words) > limit else words


def nutrients(product):
    energy = number(product['energy-kcal_100g'])
    if energy is None and (kilojoules := number(product['energy_100g'])) is not None:
        energy = kilojoules / KILOJOULES_PER_KILOCALORIE
    protein, carbs, fat = (number(product[f'{name}_100g']) for name in ('proteins', 'carbohydrates', 'fat'))
    values = [energy, protein, carbs, fat]
    if None in values or min(values) < 0 or energy > 902 or protein + carbs + fat > 101:
        return None
    fibre, alcohol = (number(product[f'{name}_100g']) or 0 for name in ('fiber', 'alcohol'))
    expected = 4 * protein + 4 * carbs + 9 * fat + 2 * fibre + 7 * alcohol
    return values if abs(expected - energy) <= max(SMALLEST_TOLERANCE, ENERGY_TOLERANCE * energy) else None


def package_grams(text):
    found = AMOUNT.search(text.lower())
    if not found:
        return ''
    count, amount, unit = found.groups()
    grams = int(count or 1) * float(amount.replace(',', '.')) * UNITS[unit]
    return f'{grams:g}' if 1 <= grams <= 3000 else ''


def serving_grams(text):
    grams = number(text)
    return f'{grams:g}' if grams and 1 <= grams <= 1000 else ''


def line(product):
    code, values = barcode(product['code']), nutrients(product)
    name, brand = clean(product['product_name'], NAME_LIMIT), clean(product['brands'].split(',')[0], BRAND_LIMIT)
    if not code:
        return 'no shop barcode', None
    if not re.search(r'[^\W\d_]{2}', name) or EMAIL.search(f'{name} {brand}'):
        return 'no name', None
    if not values:
        return 'missing or impossible values', None
    amounts = [package_grams(product['quantity']), serving_grams(product['serving_quantity'])]
    scans = product['unique_scans_n'] or '0'
    return 'kept', [code, name, brand, *(f'{round(value, 1):g}' for value in values), *amounts, scans]


def main(source, output):
    counts, lines = Counter(), {}
    for product in products(source):
        if COUNTRIES.isdisjoint(product['countries_tags'].split(',')):
            continue
        reason, found = line(product)
        counts[reason] += 1
        if found:
            lines[found[0]] = '\t'.join(found)
    output.write_text('\n'.join(lines[code] for code in sorted(lines)) + '\n', encoding='utf-8')
    print(dict(counts), f'{len(lines)} products, {output.stat().st_size // 1024} KB')


if __name__ == '__main__':
    main(sys.argv[1], Path(sys.argv[2]))
