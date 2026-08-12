// Easy-Finance — desktop shell.
//
// On startup this:
//   1. Checks whether a backend is already answering on 127.0.0.1:8000
//      (e.g. someone started it manually) -- if so, reuses it instead of
//      trying to spawn a second one on the same port (which would fail).
//   2. Otherwise spawns the Python (FastAPI/uvicorn) backend as a child
//      process pointed at the bundled `backend/` folder, redirecting its
//      output to a log file so problems are diagnosable even though this
//      is a windowed (console-less) app.
//   3. Waits (polling the port, not a fixed guess) for the backend to
//      actually come up before considering startup complete.
//   4. If it never comes up, shows a real error dialog pointing at the
//      log file instead of leaving the person staring at a silent
//      "network error" on the login screen.
//   5. Kills the backend process (if we started it) when the window closes.
//
// NOTE: this requires Python 3.10+ with the backend's dependencies already
// installed on the machine running the app (see backend/requirements.txt).
// A future improvement is freezing the backend into its own standalone
// executable (e.g. with PyInstaller) and bundling that as a Tauri
// "sidecar" instead, removing the Python dependency entirely.

#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs::{File, OpenOptions};
use std::io::Write;
use std::net::TcpStream;
use std::path::PathBuf;
use std::process::{Child, Command, Stdio};
use std::sync::Mutex;
use std::time::{Duration, Instant};

use tauri::Manager;

const BACKEND_PORT: u16 = 8000;
const STARTUP_TIMEOUT: Duration = Duration::from_secs(25);

struct BackendProcess(Mutex<Option<Child>>);

fn log_path() -> PathBuf {
    std::env::temp_dir().join("easy-finance_backend.log")
}

fn log_line(msg: &str) {
    println!("{msg}");
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(log_path()) {
        let _ = writeln!(f, "{msg}");
    }
}

/// True if something is already accepting connections on the backend port.
fn backend_is_up() -> bool {
    TcpStream::connect_timeout(
        &format!("127.0.0.1:{BACKEND_PORT}").parse().unwrap(),
        Duration::from_millis(300),
    )
    .is_ok()
}

/// Polls the backend port until it responds or `timeout` elapses.
/// Returns true if it came up in time.
fn wait_for_backend(timeout: Duration) -> bool {
    let start = Instant::now();
    while start.elapsed() < timeout {
        if backend_is_up() {
            return true;
        }
        std::thread::sleep(Duration::from_millis(400));
    }
    false
}

/// Finds the backend folder: bundled as a resource in production builds,
/// or the sibling `../../backend` folder during `tauri dev`.
fn resolve_backend_dir(app: &tauri::App) -> PathBuf {
    if let Some(resource_path) = app.path_resolver().resolve_resource("backend") {
        if resource_path.exists() {
            return resource_path;
        }
    }
    PathBuf::from("../../backend")
}

/// Windows machines almost always have `python`, not `python3`. Try each,
/// preferring whichever actually resolves on this system.
fn python_command() -> &'static str {
    for candidate in ["python", "python3", "py"] {
        if Command::new(candidate).arg("--version").output().is_ok() {
            return candidate;
        }
    }
    "python3"
}

fn main() {
    // Fresh log for this run.
    let _ = File::create(log_path());

    tauri::Builder::default()
        .manage(BackendProcess(Mutex::new(None)))
        .setup(|app| {
            if backend_is_up() {
                log_line("Backend already running on port 8000 -- reusing it.");
                return Ok(());
            }

            let backend_dir = resolve_backend_dir(app);
            let python = python_command();
            log_line(&format!(
                "Starting Easy-Finance backend from {:?} via `{}`",
                backend_dir, python
            ));

            let log_out = OpenOptions::new().create(true).append(true).open(log_path());
            let log_err = OpenOptions::new().create(true).append(true).open(log_path());

            let mut cmd = Command::new(python);
            cmd.args([
                "-m", "uvicorn", "app.main:app",
                "--host", "127.0.0.1",
                "--port", &BACKEND_PORT.to_string(),
            ])
            .current_dir(&backend_dir);

            if let Ok(f) = log_out {
                cmd.stdout(Stdio::from(f));
            }
            if let Ok(f) = log_err {
                cmd.stderr(Stdio::from(f));
            }

            match cmd.spawn() {
                Ok(child) => {
                    let state: tauri::State<BackendProcess> = app.state();
                    *state.0.lock().unwrap() = Some(child);

                    if wait_for_backend(STARTUP_TIMEOUT) {
                        log_line("Backend is up.");
                    } else {
                        log_line("Backend did not respond within the timeout.");
                        let handle = app.handle();
                        let log_str = log_path().display().to_string();
                        tauri::api::dialog::blocking::message(
                            Some(&handle.get_window("main").unwrap()),
                            "Easy-Finance",
                            format!(
                                "The backend didn't start in time.\n\n\
                                 Make sure Python and the backend's dependencies are installed \
                                 (see backend/requirements.txt).\n\n\
                                 Details were written to:\n{log_str}"
                            ),
                        );
                    }
                }
                Err(e) => {
                    log_line(&format!("Could not launch the backend process: {e}"));
                    let handle = app.handle();
                    let log_str = log_path().display().to_string();
                    tauri::api::dialog::blocking::message(
                        Some(&handle.get_window("main").unwrap()),
                        "Easy-Finance",
                        format!(
                            "Could not start the backend automatically ({e}).\n\n\
                             Make sure Python is installed and on PATH.\n\n\
                             Details were written to:\n{log_str}"
                        ),
                    );
                }
            }

            Ok(())
        })
        .on_window_event(|event| {
            if let tauri::WindowEvent::Destroyed = event.event() {
                let app_handle = event.window().app_handle();
                let state: tauri::State<BackendProcess> = app_handle.state();
                let mut guard = state.0.lock().unwrap();
                if let Some(mut child) = guard.take() {
                    let _ = child.kill();
                }
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running Easy-Finance");
}
