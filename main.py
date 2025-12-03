# main.py
from data_service import DataService, load_config
from dashboard import run_app

def main():
    cfg = load_config("config.json")
    ds = DataService(cfg)
    run_app(ds)

if __name__ == "__main__":
    main()