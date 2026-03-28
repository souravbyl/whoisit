import os
import sys
import logging
import fileutil
import loggerconfig


def _configure_log_dir(root: str, root_parent: str, log_dir_name: str) -> None:
    abs_logs = "/{}".format(log_dir_name)
    if sys.platform == "win32":
        abs_logs = fileutil._choose_file_if_present(
            os.path.join(root, log_dir_name),
            os.path.join(root_parent, log_dir_name),
            None,
        )
    else:
        abs_logs = fileutil._choose_file_if_present(
            abs_logs,
            os.path.join(root, log_dir_name),
            os.path.join(root_parent, log_dir_name),
        )
    if abs_logs is None:
        abs_logs = os.path.join(root, log_dir_name)
    os.makedirs(abs_logs, exist_ok=True)
    loggerconfig.log_setup(abs_logs)
    logging.getLogger(__name__).info(f"Logs directory set to: {abs_logs}")


def _configure_config_dir(root: str, root_parent: str, config_dir_name: str) -> str:
    cfg_file_name = "{}.txt".format(config_dir_name)
    if sys.platform == "win32":
        cfg_file = fileutil._choose_file_if_present(
            os.path.join(root, config_dir_name, cfg_file_name),
            os.path.join(root_parent, config_dir_name, cfg_file_name),
            None,
        )
    else:
        cfg_file = fileutil._choose_file_if_present(
            cfg_file,
            os.path.join(root, config_dir_name, cfg_file_name),
            os.path.join(root_parent, config_dir_name, cfg_file_name),
        )
    if cfg_file is None:
        os.makedirs(os.path.join(root, config_dir_name), exist_ok=True)
        cfg_file = os.path.join(root, config_dir_name, cfg_file_name)
    
    if not os.path.exists(cfg_file):
        raise FileNotFoundError(f"Configuration file not found: {cfg_file}")
    else:
        logging.getLogger(__name__).info(f"Config file set to: {cfg_file}")
    return os.path.abspath(cfg_file)
