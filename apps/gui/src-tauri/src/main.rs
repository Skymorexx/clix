// Prevents additional console window on Windows in release, DO NOT REMOVE!!
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use tauri::Manager;

// Learn more about Tauri commands at https://tauri.app/v1/guides/features/command
#[tauri::command]
fn greet(name: &str) -> String {
    format!("Hello, {}! You've been greeted from Rust!", name)
}

#[tauri::command]
async fn parse_file(file_path: String, schema_name: Option<String>) -> Result<String, String> {
    // TODO: Implement file parsing logic
    // This should:
    // 1. Read the file
    // 2. Send it to the FastAPI backend
    // 3. Return the parsed results

    Ok(format!("Parsing file: {} with schema: {:?}", file_path, schema_name))
}

fn main() {
    tauri::Builder::default()
        .setup(|app| {
            #[cfg(debug_assertions)]
            {
                let window = app.get_window("main").unwrap();
                window.open_devtools();
            }
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![greet, parse_file])
        .run(tauri::generate_context!())
        .expect("error while running tauri application");
}
