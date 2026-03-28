# global variables
g_data = None
g_feature_base_path = None
g_port = None

def initialize_globals(feature_base_path, port):
    global g_data, g_feature_base_path, g_port
    g_data = {}
    g_feature_base_path = feature_base_path
    g_port = port