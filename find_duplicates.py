#!/usr/bin/env python3

import os
from pathlib import Path
import hashlib
import subprocess
import mimetypes
import time

# The types of files we are looking for
types_files = (
    ".png", ".pdf",  ".txt", ".jpeg", ".jpg", ".epub", ".fb2", ".gif",
    ".svg", ".mp4", ".mov", ".avi", ".mkv", ".3gp", ".webp", ".mp3",
    ".wav", ".aiff", ".aif", ".flac", ".ogg", ".aac", ".m4a"
)


def get_file_hash(filepath, algorithm='sha256') -> str:
    """
    Get the hash of the file.

    :param filepath: The path of the file.
    :param algorithm: Type the algorithm.
    :return: Hash as a string.
    """
    hash_obj = hashlib.new(algorithm)
    try:
        with open(filepath, 'rb') as f:
            while chunk := f.read(65536):  # Reading by 64КБ
                hash_obj.update(chunk)
    except IOError as e:
        print(f"Ошибка при чтении {filepath}: {e}")
    return hash_obj.hexdigest()


def preview_file(filepath: Path):
    """
    Preview of the file.

    :param filepath: Path to the file.
    """
    mime_type, _ = mimetypes.guess_type(filepath)

    try:
        if mime_type and mime_type.startswith('image/'):
            # Images: open through the standard viewer
            subprocess.run(
                ['xdg-open', str(filepath)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        elif mime_type == 'application/pdf':
            # PDF: via the system PDF reader
            subprocess.run(
                ['xdg-open', str(filepath)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        elif mime_type and mime_type.startswith('video/'):
            # Video: via the system player
            try:
                subprocess.run(
                    ['xdg-open', str(filepath)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                pass

        elif mime_type and mime_type.startswith('audio/'):
            # Аудио: пытаемся открыть через системный плеер или консольный плеер
            try:
                # 1. Пробуем системный плеер (через xdg-open)
                subprocess.run(
                    ['xdg-open', str(filepath)],
                    check=True,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=1
                )
            except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
                pass
        else:
            print(
                f"Предварительный просмотр не поддерживается для: {filepath.suffix}")
    except Exception as e:
        print(f"Не удалось открыть файл: {e}")


def safe_remove_file(file_path: Path) -> bool:
    """
    Safely delete the verification file.

    :param file_path: Path to the file.
    :return: bool.
    """
    try:
        if not file_path.exists():
            print(f"Файл не существует: {file_path}")
            return False
        if not file_path.is_file():
            print(f"Это не файл (возможно, директория): {file_path}")
            return False

        file_path.unlink()  # удаление
        print(f"✅ Удален: {file_path}")
        return True
    except PermissionError:
        print(f"❌ Нет прав на удаление: {file_path}")
        return False
    except Exception as e:
        print(f"❌ Ошибка при удалении {file_path}: {e}")
        return False


def compare(lst_files: list[str]) -> list[str]:
    """
    Find duplicates of files.

    :param lst_files: List with files.
    :return: List with strings, where string is path to the file.
    """
    size_map: dict[int, list] = {}
    hash_map: dict[str, str] = {}
    duplicates: list[str] = []

    # Group by size
    for file in lst_files:
        size = os.path.getsize(file)
        size_map.setdefault(size, []).append(file)

    # We check hashes only for files with the same size.
    for size, files in size_map.items():
        if len(files) < 2:
            continue
        for file in files:
            h: str = get_file_hash(file)
            if h in hash_map:
                duplicates.append(file)
            else:
                hash_map[h] = file
    return duplicates


def remove_duplication(duplicates: list[str], mode: str):
    """
    Delete it with confirmation or all at once.

    :param duplicates: List with duplicates.
    :param mode: Deletion mode: manual with viewing or automatic
        deletion of all files.
    :return: None.
    """
    deleted_count = 0
    for dup in duplicates:
        dup_path = Path(dup)
        print(f"!→ Дубликат: {dup_path} ", end="")
        if mode == "y":
            preview_file(dup_path)
            answer = input(
                " Удалить этот файл? (y/n, q для выхода): ").strip().lower()
            if answer == 'q':
                print("Прервано пользователем.")
                break
            elif answer == 'n':
                print("  Файл сохранён.\n")

        if safe_remove_file(dup_path):
            deleted_count += 1
    print(f"\nГотово! Удалено {deleted_count} файлов.")
    countdown()


def check_is_directory(path: str) -> bool:
    """
    Checking user input, whether the directory exists or not.

    :param path: The entered directory.
    :return: bool
    """
    if os.path.isdir(path):
        return True
    print("Такой директории не существует.")
    return False


def countdown():
    """Countdown before work is completed."""
    print("Работа завершена. \nТерминал будет закрыт через: ", end="")
    for i in range(5, -1, -1):
        time.sleep(1)
        print(i, end=" ", flush=True)


def walk_directory():
    """Find all the files in the directory and send them for analysis."""
    compare_files: list[str] = []
    input_dir = input("Директория для анализа: ")
    if not check_is_directory(input_dir):
        return

    for root_path, dirs, files in os.walk(input_dir):
        #  We exclude hidden directories.
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for file in files:
            file_path = Path(root_path) / file
            if (
                    file_path.suffix.lower() in types_files
                    and file_path.stat().st_size < 1024**3  # < 1Гб
            ):
                compare_files.append(str(file_path))
    duplicates = compare(compare_files)

    if not duplicates:
        print("Дубликаты не найдены.")
        countdown()
        return

    print(f"Найдено {len(duplicates)} дубликатов.\n")

    # We ask for the deletion mode.
    print("Выберите режим удаления:")
    print("  y — поштучно с подтверждением")
    print("  a — все сразу без подтверждения")
    print("  q — выйти без удаления")
    mode = input("Ваш выбор (y/a/q): ").strip().lower()

    if mode == 'q':
        print("Прервано пользователем.")
        countdown()
        return
    remove_duplication(duplicates, mode)


if __name__ == "__main__":
    walk_directory()
