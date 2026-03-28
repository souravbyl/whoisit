import os
import logging
import logging.handlers


def log_setup(
    log_dir: str,
    log_file_name: str = "spearec.log",
    when: str = "H",
    interval: int = 1,
    backup_count: int = 48,
    loglevel: int = logging.INFO,
):
    log_handler = logging.handlers.TimedRotatingFileHandler(
        os.path.join(log_dir, log_file_name),
        when=when,
        interval=interval,
        backupCount=backup_count,
    )
    formatter = logging.Formatter(
        "%(asctime)s %(process)d:%(thread)d %(levelname)s %(name)s %(funcName)s:%(lineno)d: %(message)s",
        "%b %d %H:%M:%S",
    )
    log_handler.suffix = "%Y%m%d.log"
    log_handler.setFormatter(formatter)
    # Configure logger
    logging.basicConfig()
    logger = logging.getLogger()
    logger.addHandler(log_handler)
    logger.setLevel(loglevel)
