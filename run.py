"""
Запуск калькулятора Эрланга.

Используйте этот файл, чтобы:
  • запустить приложение:   python run.py
  • собрать .exe:           pyinstaller --onefile --windowed --collect-all docx run.py
"""

from erlang_calc.app import main

if __name__ == "__main__":
    main()
