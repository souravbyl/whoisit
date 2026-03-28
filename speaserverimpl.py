from http.server import BaseHTTPRequestHandler
import json
import tempfile
import os
import cgi
import logging
import picklestore
import spearec
from urllib.parse import urlparse, parse_qs
import urllib.parse
import traceback
import globalstore
import apis
import fieldnames
import torchaudio


class SpeaServerImpl(BaseHTTPRequestHandler):
    def __init__(
        self,
        *args,
        store: picklestore.PickleStore,
        rec_model: spearec.SpeaRec,
        **kwargs,
    ):
        self.store: picklestore.PickleStore = store
        self.rec_model = rec_model
        super().__init__(*args, **kwargs)

    def log_message(self, format, *args) -> None:
        pass  # Override to disable default logging

    def __send_response(
        self, status_code=200, content_type="application/json", body=None
    ):
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.end_headers()
        if body is not None:
            self.wfile.write(json.dumps(body).encode("utf-8"))

    def __handle_register_voice(self):
        try:
            content_type = self.headers.get("Content-Type")
            if not content_type:
                self.__send_response(
                    status_code=400, body={"error": "Content-Type header is missing"}
                )
                return
            if not content_type.startswith("multipart/form-data"):
                self.__send_response(
                    status_code=400,
                    body={"error": "Content-Type must be multipart/form-data"},
                )
                return

            form = cgi.FieldStorage(
                fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST"}
            )
            name = form.getvalue("name")
            metadata_str = form.getvalue(fieldnames.Col_Metadata, "")
            files = form["files"] if "files" in form else None
            if not name:
                self.__send_response(
                    status_code=400, body={"error": f"'name' is required"}
                )
                return
            if files is None:
                self.__send_response(
                    status_code=400,
                    body={"error": "No audio files provided for registration"},
                )
                return

            # parse metadata if provided; otherwise create from name
            if metadata_str:
                try:
                    metadata = json.loads(metadata_str)
                    metadata["name"] = name
                except json.JSONDecodeError:
                    metadata = {"name": name}
            else:
                metadata = {"name": name}

            if isinstance(files, list):
                file_list = files
            else:
                file_list = [files]

            # Collect all embeddings first
            embeddings = []
            tmppath = tempfile.mkdtemp()
            for file_item in file_list:
                try:
                    tmpfile = os.path.join(tmppath, file_item.filename)
                    with open(tmpfile, "wb") as f:
                        f.write(file_item.file.read())
                    waveform, sample_rate = torchaudio.load(tmpfile)
                    embedding = self.rec_model.get_embeddings_from_waveform(waveform)
                    embeddings.append(embedding)
                    os.remove(tmpfile)
                except Exception as e:
                    pass  # skip invalid files
            os.rmdir(tmppath)

            # Store all embeddings by averaging them
            if len(embeddings) == 0:
                self.__send_response(
                    status_code=400,
                    body={"error": "No valid audio files provided for registration"},
                )
                return

            speaker_id = self.store.store(-1, embedding=embeddings, metadata=metadata)
            logging.getLogger(__name__).info(
                f"Registered voice for speaker ID: {speaker_id}"
            )
            self.__send_response(
                status_code=201,
                body={
                    fieldnames.Col_Person_Id: speaker_id,
                    "status": "registered",
                    "files_processed": len(embeddings),
                    "message": f"Voice registered for speaker ID: {speaker_id}",
                },
            )
        except Exception as e:
            logging.getLogger(__name__).error(
                f"Error in __handle_register_voice: {str(e)}: {traceback.format_exc()}"
            )
            self.__send_response(
                status_code=500, body={"error": "Internal server error"}
            )

    def __handle_list_voices(self):
        if globalstore.g_data is None or len(globalstore.g_data) == 0:
            self.__send_response(status_code=200, body={"voices": []})
            return
        voices = []
        for speaker in globalstore.g_data:
            voice_info = {
                fieldnames.Col_Person_Id: speaker,
                fieldnames.Col_Metadata: globalstore.g_data[speaker][
                    fieldnames.Col_Metadata
                ],
            }
            voices.append(voice_info)
        logging.getLogger(__name__).info(f"Listed {len(voices)} registered voices.")
        self.__send_response(
            status_code=200, body={"voices": voices, "count": len(voices)}
        )

    def __handle_match_voice(self):
        try:
            if globalstore.g_data is None or len(globalstore.g_data) == 0:
                self.__send_response(
                    status_code=200,
                    body={"message": "No registered voices to match against"},
                )
                return

            content_type = self.headers.get("Content-Type")
            if not content_type:
                self.__send_response(
                    status_code=400, body={"error": "Content-Type header is missing"}
                )
                return
            if not content_type.startswith("multipart/form-data"):
                self.__send_response(
                    status_code=400,
                    body={"error": "Content-Type must be multipart/form-data"},
                )
                return

            form = cgi.FieldStorage(
                fp=self.rfile, headers=self.headers, environ={"REQUEST_METHOD": "POST"}
            )
            matching_threshold = (
                float(form.getvalue("matching_threshold"))
                if form.getvalue("matching_threshold")
                else 0.75
            )
            files = form["files"] if "files" in form else None
            if files is None:
                self.__send_response(
                    status_code=400, body={"error": "No files provided for matching"}
                )
                return

            # Make sure to process the first file only
            file_item = files[0] if isinstance(files, list) else files

            tmppath = tempfile.mkdtemp()
            tmpfile = os.path.join(tmppath, file_item.filename)
            with open(tmpfile, "wb") as f:
                f.write(file_item.file.read())

            waveform, sample_rate = torchaudio.load(tmpfile)
            new_embedding = self.rec_model.get_embeddings_from_waveform(waveform)
            os.remove(tmpfile)
            os.rmdir(tmppath)

            max_similarity = -1.0
            matched_speaker_id = None
            matched_metadata = None

            for speaker_id, speaker_data in globalstore.g_data.items():
                stored_embedding = speaker_data[fieldnames.Col_Embedding]
                similarity = self.rec_model.calculate_cosine_similarity(
                    new_embedding, stored_embedding
                )
                if similarity > max_similarity:
                    max_similarity = similarity
                    matched_speaker_id = speaker_id
                    matched_metadata = speaker_data[fieldnames.Col_Metadata]

            if max_similarity >= matching_threshold:
                logging.getLogger(__name__).info(
                    f"Voice matched with speaker ID: {matched_speaker_id} (similarity: {max_similarity})"
                )
                self.__send_response(
                    status_code=200,
                    body={
                        fieldnames.Col_Person_Id: matched_speaker_id,
                        fieldnames.Col_Metadata: matched_metadata,
                        "similarity": float(max_similarity),
                    },
                )
            else:
                logging.getLogger(__name__).info(
                    f"No matching voice found (max similarity: {max_similarity})"
                )
                self.__send_response(
                    status_code=200, body={"message": "No matching voice found"}
                )
        except Exception as e:
            logging.getLogger(__name__).error(
                f"Error in __handle_match_voice: {str(e)}: {traceback.format_exc()}"
            )
            self.__send_response(
                status_code=500, body={"error": "Internal server error"}
            )

    def do_HEAD(self):
        self.__send_response(status_code=200, content_type="text/plain")

    def end_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header(
            "Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS"
        )
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")
        self.send_header("Access-Control-Max-Age", "86400")
        super().end_headers()

    def do_OPTIONS(self):
        self.__send_response(status_code=200)

    def do_GET(self):
        # Parse the URL and query parameters
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query_params = parse_qs(parsed_path.query)

        logging.getLogger(__name__).info(
            f"GET: {urllib.parse.unquote(self.path)} Query: {query_params}"
        )

        if path == apis.Ping_Api_Prefix:
            self.__send_response(
                status_code=200, body={"message": "Welcome to the spearec server!"}
            )
        elif path == apis.Voice_Api_Prefix:
            self.__handle_list_voices()
        else:
            self.__send_response(status_code=404, body={"error": "Endpoint not found"})

    def do_POST(self):
        # Parse the URL
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query_params = parse_qs(parsed_path.query)

        logging.getLogger(__name__).info(
            f"POST: {urllib.parse.unquote(self.path)}, Query: {query_params}"
        )

        if path == apis.Voice_Api_Prefix:
            self.__handle_register_voice()
        elif path == apis.Match_Api_Prefix:
            self.__handle_match_voice()
        else:
            self.__send_response(status_code=404, body={"error": "Endpoint not found"})

    def do_DELETE(self):
        # Parse the URL and query parameters
        parsed_path = urlparse(self.path)
        path = parsed_path.path
        query_params = parse_qs(parsed_path.query)

        logging.getLogger(__name__).info(
            f"DELETE: {urllib.parse.unquote(self.path)}, Query: {query_params}"
        )

        if self.path.startswith(apis.Voice_Api_Prefix + "/"):
            speaker_id = int(self.path.split("/")[-1])
            self.store.delete(speaker_id)
            self.__send_response(
                status_code=200,
                body={"message": f"Deleted data for Speaker ID: {speaker_id}"},
            )
        else:
            self.__send_response(status_code=404, body={"error": "Endpoint not found"})
