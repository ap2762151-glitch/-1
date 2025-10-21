from .main import main
import asyncio
import sys


def run_web() -> None:
    import uvicorn
    uvicorn.run("tg_analytics_bot.app.web.server:app", host="0.0.0.0", port=8000, reload=False)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "web":
        run_web()
    else:
        asyncio.run(main())
