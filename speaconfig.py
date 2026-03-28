import configparser
import os

class SpearecConfig:
    def __init__(self, config_file: str):
        self.__config_abs_path = os.path.abspath(config_file)
        self.__config = None
        if os.path.exists(self.__config_abs_path):
            self.__config = configparser.RawConfigParser()
            if len(self.__config.read(self.__config_abs_path)) <= 0:
                self.__config = None
                raise RuntimeError(f"Failed to read config file at {self.__config_abs_path}")

    def has(self, section, key):
        if self.__config is None:
            return False
        if not self.__config.has_section(section=section):
            return False
        return self.__config.has_option(section=section, option=key)
    
    def get(self, section, key, fallback=None):
        if self.__config is None:
            return fallback
        if not self.__config.has_section(section=section):
            return fallback
        return self.__config.get(section=section, option=key)
    
    def set(self, section, key, value):
        if self.__config is None:
            return None
        if not self.__config.has_section(section=section):
            self.__config.add_section(section=section)
        self.__config.set(section=section, option=key, value=value)
        with open(self.__config_abs_path, 'w') as f:
            self.__config.write(f)