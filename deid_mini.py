#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
clean-text-deid-ru · Базовый локальный скрипт сквозного обезличивания русских текстов перед ИИ.
Лицензия: MIT. Работает на стандартной библиотеке Python 3 (0 внешних зависимостей, 0 сетевых запросов).

Что маскирует сквозными номерами (сохраняя связи внутри документа):
  - ООО / АО / ПАО / ЗАО / ИП в кавычках -> [Компания_1]
  - ФИО (Фамилия Имя Отчество / И.О.) -> [Человек_1]
  - ИНН и КПП -> [Реквизит_1]
  - 20-значные расчётные и корр. счета (407.., 408.., 301..) -> [Счёт_1]
  - Телефоны РФ, e-mail, серии/номера паспортов и банковских карт -> [Телефон_1], [Почта_1], [Документ_1]

Запуск:
  python3 deid_mini.py договор.txt -o договор_очищено.txt --map таблица_замен.json
  python3 deid_mini.py --demo
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

PATTERNS = [
    ("Компания", re.compile(r"(?:ООО|ОАО|ЗАО|ПАО|АО|ИП)\s+«[^»]{2,60}»")),
    ("Счёт", re.compile(r"\b(?:407|408|301)\d{17}\b")),
    ("Реквизит", re.compile(r"\b(?:ИНН|КПП|ОГРН|ОГРНИП)\s*[:№]?\s*\d{9,15}\b", re.I)),
    ("Почта", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    ("Телефон", re.compile(r"(?<!\d)(?:\+7|8)[\s\-\(]*\d{3}[\s\-\)]*\d{3}[\s\-]*\d{2}[\s\-]*\d{2}(?!\d)")),
    ("Документ", re.compile(r"\b\d{2}\s?\d{2}\s?\d{6}\b|\b(?:\d[ -]?){16}\b")),
    ("Человек", re.compile(r"\b[А-ЯЁ][а-яё]{2,22}\s+[А-ЯЁ][а-яё]{2,20}\s+[А-ЯЁ][а-яё]{3,24}(?:ич|на)\b")),
]

DEMO_TEXT = (
    "Договор № 15 от 12.03.2026 между ООО «ТехноСнабПлюс» (ИНН 7701234567, КПП 770101001, "
    "р/с 40702810900000012345) и представителем Смирновым? Нет, подписывает Смирнов Алексей Викторович, "
    "тел. +7 (916) 555-44-33, a.smirnov@tehnosnab-example.ru. Повторно: ООО «ТехноСнабПлюс» обязуется поставить товар."
)


def deidentify(text: str) -> tuple[str, dict[str, str]]:
    mapping: dict[str, str] = {}
    counters: dict[str, int] = {}

    for label, regex in PATTERNS:
        def repl(match: re.Match) -> str:
            val = match.group(0)
            key = re.sub(r"\s+", " ", val.strip())
            if key not in mapping:
                counters[label] = counters.get(label, 0) + 1
                mapping[key] = f"[{label}_{counters[label]}]"
            return mapping[key]

        text = regex.sub(repl, text)
    return text, mapping


def main() -> int:
    ap = argparse.ArgumentParser(description="Локальное сквозное обезличивание текста перед отправкой в LLM")
    ap.add_argument("input", nargs="?", help="Входной .txt/.md файл")
    ap.add_argument("-o", "--output", help="Путь для очищенного текста")
    ap.add_argument("--map", dest="map_path", help="Сохранить локальную таблицу замен (JSON, хранить у себя!)")
    ap.add_argument("--demo", action="store_true", help="Показать пример работы на выдуманной строке")
    args = ap.parse_args()

    if args.demo:
        cleaned, mp = deidentify(DEMO_TEXT)
        print("=== БЫЛО ===\n" + DEMO_TEXT)
        print("\n=== СТАЛО ===\n" + cleaned)
        print(f"\nЗаменено уникальных сущностей: {len(mp)}. Напоминание: перед отправкой наружу проверьте косвенные падежи глазами.")
        return 0

    if not args.input:
        ap.print_help()
        return 1

    src = Path(args.input)
    cleaned, mp = deidentify(src.read_text(encoding="utf-8"))
    out_path = Path(args.output) if args.output else src.with_name(src.stem + "_cleaned" + src.suffix)
    out_path.write_text(cleaned, encoding="utf-8")
    if args.map_path:
        Path(args.map_path).write_text(json.dumps(mp, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Готово: {out_path} (уникальных замен: {len(mp)}).")
    print("Важно: автоматика снимает типовой слой реквизитов; перед передачей документа третьим лицам обязательно прочитайте текст глазами.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
