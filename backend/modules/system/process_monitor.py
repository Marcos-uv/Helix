import psutil

WATCHED_PROCESSES = {
    "Ollama": "ollama",
    "Obsidian": "obsidian",
    "Discord": "discord",
    "Opera": "opera",
    "Postgres": "postgres",
}

def get_running_processes():
    running = set()

    for process in psutil.process_iter(["name"]):
        try:
            name = process.info["name"]

            if name:
                running.add(name.lower())
        
        except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
            continue
    
    return running

def get_watched_processes_status():
    running_processes = get_running_processes()

    return {
        app_name: process_name.lower() in running_processes
        for app_name, process_name in WATCHED_PROCESSES.items()
    }