"""Interactive Python launcher; run from any working directory."""
from envelope_ui import launch

if __name__ == "__main__":
    EXIT_CODE = launch(('episode', 'E3', 'E3T3_build'))
