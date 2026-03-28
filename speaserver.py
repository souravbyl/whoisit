import logging
from functools import partial
from http.server import HTTPServer
import sys
from threading import Thread
import spearec
import picklestore
import speaserverimpl

class SpeaServer:
    def __init__(self, port: int, store: picklestore.PickleStore,
                 rec_model: spearec.SpeaRec):
        self.__thread = None
        self.__server = None
        self.__port = port
        self.__alive = False
        self.__store = store
        self.__rec_model = rec_model
        logging.getLogger(__name__).info("SpeaServer initialized")
    
    def _server_fn(self):
        self.__server.serve_forever()
    
    def start(self):
        try:
            self.__alive = True
            addr = ('0.0.0.0', self.__port)
            handler = partial(speaserverimpl.SpeaServerImpl,
                              store=self.__store,
                              rec_model=self.__rec_model)
            self.__server = HTTPServer(addr, handler)
            self.__thread = Thread(target=self._server_fn, daemon=True)
            self.__thread.start()
            logging.getLogger(__name__).info(f"Server started on port {self.__port}")
        except Exception as e:
            logging.getLogger(__name__).error(f"Failed to start server: {e}")
            self.__alive = False
            sys.exit(1)
    
    def stop(self):
        if self.__alive:
            try:
                logging.getLogger(__name__).info("Stopping server...")
                self.__server.shutdown()
                self.__thread.join()
                self.__alive = False
                logging.getLogger(__name__).info("Server stopped")
            except Exception as e:
                logging.getLogger(__name__).error(f"Error stopping server: {e}")