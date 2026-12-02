from pathlib import Path
import subprocess
import minecraft_launcher_lib as mll

MINECRAFT_DIR = Path.home() / ".my_custom_launcher"
# We create the directory for the launcher (temporary location, will add a way to choose path directory later)
MINECRAFT_DIR.mkdir(parents=True, exist_ok=True)
MINECRAFT_DIR = str(MINECRAFT_DIR) # We parse the path into a string to use it later


def install_version(version_id: str) -> None:
    """Downloads files for a particular version and installs them.

    Args:
        version_id: Version identifier.
    """

    # Only useful for debugging, but will likely not be a problem (I hope).
    callback_dict = {
        "setStatus": lambda text: print(f"[STATUS] {text}"),
        "setProgress": lambda value: print(f"\r[PROGRESS] {value}", end=" "), # Makes more sense to have progress number and status string on same line.
        #"setMax": lambda value: print(f"[MAX] {value}") A bit useless, except if game won't start.
    }

    mll.install.install_minecraft_version(
        version_id, MINECRAFT_DIR, callback=callback_dict
    )
    print("\nFinished installing.")


def build_launch_command(version_id: str, username: str) -> list[str]:
    """Builds the java command to launch Minecraft.

    Args:
        version_id: Version identifier.
        username: Minecraft Username;

    Returns:
        Minecraft command to launch Minecraft as a list to execute it in a subprocess.
    """
    options = {
        "username": username,
        "uuid": "00000000-0000-0000-0000-000000000000",  # Fake UUID for testing.
        "token": "",
    }
    return mll.command.get_minecraft_command(version_id, MINECRAFT_DIR, options)


def launch_minecraft(version_id: str, username: str) -> int:
    """Starts Minecraft. (self-explanatory)

    Args:
        version_id: Version identifier.
        username: Minecraft Username.

    Returns:
        Exit code (0 if fine, else error).
    """
    cmd = build_launch_command(version_id, username)

    print("Launching Minecraft...")
    process = subprocess.Popen(
        cmd,
        cwd=MINECRAFT_DIR,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,  # Fuses stderr and stdout to have both into the console.
        text=True,
        bufsize=1,
    )

    # Reading log of subprocess to print out anything.
    for line in process.stdout:
        print(line, end="")

    exit_code = process.wait()
    if exit_code != 0:
        print(f"\nMinecraft stopped with error code : {exit_code}.")
    else:
        print("\nMinecraft closed without errors.")
    return exit_code



if __name__ == "__main__":

    latest = mll.utils.get_latest_version()["release"]

    install_version(latest)

    launch_minecraft(latest, username="TestPlayer")
