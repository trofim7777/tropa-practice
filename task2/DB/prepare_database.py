import argparse
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory


DATABASE_FOLDER = Path(__file__).resolve().parent


def prepare_database(destination):
    with TemporaryDirectory(dir=destination.parent) as temp_dir:
        candidate = Path(temp_dir) / destination.name
        with closing(sqlite3.connect(candidate)) as connection:
            for filename in ('db.sqlite3.sql', 'constraints.sql'):
                sql = (DATABASE_FOLDER / filename).read_text(encoding='utf-8-sig')
                connection.executescript(sql)
        destination.hardlink_to(candidate)


def main():
    parser = argparse.ArgumentParser(description='Создать рабочую SQLite-базу с ограничениями задания № 1.')
    parser.add_argument('destination', type=Path, help='Путь к новому файлу SQLite')
    args = parser.parse_args()
    try:
        prepare_database(args.destination)
    except FileExistsError:
        parser.exit(1, f'Файл уже существует: {args.destination}\n')
    print(args.destination.resolve())


if __name__ == '__main__':
    main()
