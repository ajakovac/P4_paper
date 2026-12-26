"""Interactive Python launcher; run from any working directory."""
from envelope_ui import launch

if __name__ == "__main__":
    EXIT_CODE = launch(('episode', 'E1', 'E2T7'))
