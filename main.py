import logging
import os.path
import signal
import sys
import spearec
import picklestore
from speaconfig import SpearecConfig
import globalstore
from speaserver import SpeaServer
from time import sleep
import spearec_config


def main():
    # read configuration from file
    root = os.getcwd()
    root_parent = os.path.abspath(os.path.join(root, os.pardir))
    
    # configure log directory
    abs_logs = spearec_config._configure_log_dir(root, root_parent, "logs")
    
    # configure config file
    f_spea_config = spearec_config._configure_config_dir(root, root_parent, "config")

    pickle_path = os.path.join(root, "featuredb")
    server_port = 5044

    # configation level 1- read from config file
    spea_config = SpearecConfig(f_spea_config)
    if spea_config.has("Storage", "Path"):
        pickle_path = spea_config.get("Storage", "Path")
    if spea_config.has("Server", "Port"):
        server_port = int(spea_config.get("Server", "Port"))
    logging.getLogger(__name__).info(
        f"Configuration - Pickle Path: {pickle_path}, Server Port: {server_port}"
    )
    server = None
    globalstore.initialize_globals(feature_base_path=pickle_path, port=server_port)

    def signal_handler(sig, frame):
        logging.getLogger(__name__).info("Signal received, shutting down server...")
        if server is not None:
            server.stop()
            logging.getLogger(__name__).info("Server stopped successfully.")
        sys.exit(0)

    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGSEGV, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)

    picklestore_obj = picklestore.PickleStore(
        store_path=globalstore.g_feature_base_path
    )
    spearec_obj = spearec.SpeaRec()

    server = SpeaServer(
        rec_model=spearec_obj, store=picklestore_obj, port=globalstore.g_port
    )
    server.start()

    # Keep the main thread alive to listen for signals
    try:
        while True:
            sleep(1)
    except KeyboardInterrupt:
        logging.getLogger(__name__).info(
            "KeyboardInterrupt received, shutting down server..."
        )
        signal_handler(signal.SIGINT, None)


if __name__ == "__main__":
    main()
