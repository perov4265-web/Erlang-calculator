"""Точка входа приложения: запуск GUI-калькулятора Эрланга."""

from .gui import ErlangApp


def main():
    """Запускает графическое приложение."""
    app = ErlangApp()
    app.mainloop()


if __name__ == "__main__":
    main()
