"""Entry point for the real estate chiban survey tool."""


def _initialize_sta_com() -> None:
    """WebView2 must be created from a single-threaded COM apartment."""
    import ctypes

    coinit_apartmentthreaded = 0x2
    rpc_e_changed_mode = -2147417850
    result = ctypes.windll.ole32.CoInitializeEx(None, coinit_apartmentthreaded)
    if result not in (0, 1, rpc_e_changed_mode):
        raise OSError(f"CoInitializeEx failed: HRESULT {result}")


def main() -> None:
    _initialize_sta_com()

    from src.ui.app import run_app

    run_app()


if __name__ == "__main__":
    main()
