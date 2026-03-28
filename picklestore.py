import os
import pickle
from pathlib import Path
from typing import Dict, Optional, List, Union
import numpy as np
import globalstore
import fieldnames
import logging

class PickleStore:
    def __init__(self, store_path: Union[str, Path]):
        self.store_path = Path(store_path)
        self.store_path.mkdir(parents=True, exist_ok=True)
        self.data: Dict[str, np.ndarray] = {}
        logging.getLogger(__name__).info(f"PickleStore initialized at {self.store_path}")
        self._load_store()
    
    def __get_next_max_id(self) -> int:
        existing_ids = [
            int(p.stem.split('_')[1]) for p in self.store_path.glob('person_*.pkl')
            if p.stem.split('_')[1].isdigit()
        ]
        next_id = max(existing_ids, default=0) + 1
        logging.getLogger(__name__).info(f"Next available person ID: {next_id}")
        return next_id

    def _load_store(self):
        # find all pickle files in the directory
        pickle_files = list(self.store_path.glob('person_*.pkl'))
        if not pickle_files:
            logging.getLogger(__name__).info(f"No pickle files found in {self.store_path}")
            return
        # load each pickle file
        for pkl_file in pickle_files:
            with open(pkl_file, 'rb') as f:
                person_data = pickle.load(f)
            globalstore.g_data[person_data[fieldnames.Col_Person_Id]] = {
                fieldnames.Col_Embedding: person_data[fieldnames.Col_Embedding],
                fieldnames.Col_Metadata: person_data.get(fieldnames.Col_Metadata, {})
            }
            logging.getLogger(__name__).info(f"Loaded "
                f"Person ID: {person_data[fieldnames.Col_Person_Id]}, "
                f"Embedding shape: {person_data[fieldnames.Col_Embedding].shape}, "
                f"Metadata: {person_data.get(fieldnames.Col_Metadata, {})}"
            )
        logging.getLogger(__name__).info(
            f"Loaded {len(pickle_files)} pickle files from {self.store_path}."
            f" Total persons in store: {len(globalstore.g_data)}")
    
    def store(self, person_id: int, embedding: Union[np.ndarray, List[np.ndarray]],
              metadata: Optional[Dict] = None) -> int:
        """
        Store embedding and metadata for a person in a pickle file.
        If multiple embeddings are provided, they will be averaged.

        Arguments:
            person_id -- ID of the person to store data for. If person_id is None, a new ID will be generated.
            embedding -- Embedding array or list of arrays to store.
            metadata -- Optional dictionary of metadata to store.
        
        Returns:
            Success -- The person_id used for storage.
            Failure -- Raises exception on failure.
        """
        if person_id is None or person_id < 0:
            person_id = self.__get_next_max_id()
        
        if not isinstance(person_id, int):
            raise ValueError("person_id must be an integer.")
        
        # Handle multiple embeddings by averaging
        if isinstance(embedding, list):
            if len(embedding) == 0:
                raise ValueError("Embedding list must contain at least one numpy array.")
            for emb in embedding:
                if not isinstance(emb, np.ndarray):
                    raise ValueError("All items in embedding list must be numpy arrays.")
            final_embedding = np.mean(np.array(embedding), axis=0)
            logging.getLogger(__name__).info(f"Averaged {len(embedding)} embeddings for Person ID: {person_id}")
        elif isinstance(embedding, np.ndarray):
            final_embedding = embedding
        else:
            raise ValueError("Embedding must be a numpy array or a list of numpy arrays.")

        # Prepare data to store
        person_data = {
            fieldnames.Col_Person_Id: person_id,
            fieldnames.Col_Embedding: final_embedding,
            fieldnames.Col_Metadata: metadata or {}
        }

        # Generate pickle file path and store data
        pkl_file_path = os.path.join(self.store_path, f"person_{person_id}.pkl")
        with open(pkl_file_path, 'wb') as f:
            pickle.dump(person_data, f)
        logging.getLogger(__name__).info(f"Stored data for Person ID: {person_id} at {pkl_file_path}")

        # Update in-memory store
        globalstore.g_data[person_id] = {
            fieldnames.Col_Embedding: final_embedding,
            fieldnames.Col_Metadata: metadata or {}
        }
        return person_id

    def delete(self, person_id: int):
        """
        Delete the pickle file and in-memory data for a given person ID.
        Arguments:
            person_id -- ID of the person to delete data for.
        """
        pkl_file_path = os.path.join(self.store_path, f"person_{person_id}.pkl")
        if os.path.exists(pkl_file_path):
            os.remove(pkl_file_path)
            logging.getLogger(__name__).info(f"Deleted pickle file for Person ID: {person_id} at {pkl_file_path}")
        else:
            logging.getLogger(__name__).warning(f"Pickle file for Person ID: {person_id} does not exist at {pkl_file_path}")
        if person_id not in globalstore.g_data:
            pass
        else:
            del globalstore.g_data[person_id]
        logging.getLogger(__name__).info(f"Deleted in-memory data for Person ID: {person_id}")

    def get_embedding(self, person_id: int) -> Optional[np.ndarray]:
        """
        Retrieve the embedding for a given person ID.
        Arguments:
            person_id -- ID of the person to retrieve embedding for.
        Returns:
            The embedding numpy array if found, else None.
        """
        person_data = globalstore.g_data.get(person_id)
        if person_data:
            return person_data.get(fieldnames.Col_Embedding)
        logging.getLogger(__name__).warning(f"No data found for Person ID: {person_id}")
        return None