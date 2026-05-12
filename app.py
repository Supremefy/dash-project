from dash import Dash

from src.callbacks import register_callbacks
from src.layout import create_layout


app = Dash(
    __name__,
    suppress_callback_exceptions=True,
    title="Mining Trading Platform",
)
server = app.server
app.layout = create_layout()
register_callbacks(app)


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=8050)
