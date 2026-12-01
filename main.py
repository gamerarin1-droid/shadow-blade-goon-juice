"""Shadow Blade — start the game.

    py main.py            full-screen app (mouse + keyboard)
    py main.py --classic  original scrolling terminal version

Install requirements first:  py -m pip install -r requirements.txt
"""

import sys


def main():
    if "--classic" in sys.argv:
        from shadowblade.frontends.classic import run
        run()
        return
    try:
        from shadowblade.frontends.textual_app import run
    except ImportError:
        print("The full-screen version needs Textual. Install it with:")
        print("    py -m pip install -r requirements.txt")
        print("Starting the classic version instead...\n")
        from shadowblade.frontends.classic import run
    run()


if __name__ == "__main__":
    main()
