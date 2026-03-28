from speechbrain.pretrained import SpeakerRecognition
from sklearn.metrics.pairwise import cosine_similarity
import logging

class SpeaRec:
    def __init__(self, model_source="speechbrain/spkrec-ecapa-voxceleb"):
        self.__model_source = model_source
        self.__model = None
        logging.getLogger(__name__).info(f"Initialized with {self.__model_source}")
        self.__load()

    def __load(self):
        if self.__model is None:
            self.__model = SpeakerRecognition.from_hparams(source=self.__model_source)
            logging.getLogger(__name__).info(f"Model loaded successfully")
    
    def get_embeddings_from_waveform(self, waveform):
        if self.__model is None:
            raise RuntimeError('Model not loaded')
        embeddings = self.__model.encode_batch(waveform)
        return embeddings.squeeze().detach().cpu().numpy()
    
    def calculate_cosine_similarity(self, emb1, emb2):
        similarity = cosine_similarity(emb1.reshape(1, -1), emb2.reshape(1, -1))[0][0]
        return similarity