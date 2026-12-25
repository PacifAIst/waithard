//! Builds Wait Hard. `cargo xtask web` makes the page in `dist`. `cargo xtask plain` does the same for places that
//! forbid `WebAssembly`.

use std::error::Error;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::{env, fs};

use wasm_bindgen_cli_support::Bindgen;

type Result<T = ()> = std::result::Result<T, Box<dyn Error>>;

const TARGET: &str = "wasm32-unknown-unknown";

fn main() -> Result {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .ok_or("no project folder")?;
    match env::args().nth(1).as_deref() {
        Some("web") => web(root, &[]),
        Some("plain") => web(root, &["--plain"]),
        _ => Err("use: cargo xtask web | plain".into()),
    }
}

/// The rules as `WebAssembly`, and around them the page with `web/build.mjs`.
fn web(root: &Path, how: &[&str]) -> Result {
    run(Command::new(env!("CARGO")).current_dir(root).args([
        "build",
        "--release",
        "--target",
        TARGET,
        "-p",
        "hatch-web",
    ]))?;
    let target = env::var_os("CARGO_TARGET_DIR").map_or_else(|| root.join("target"), PathBuf::from);
    let rules = root.join("build/rules");
    fs::create_dir_all(&rules)?;
    let page = root.join("web");
    if !page.join("node_modules").exists() {
        run(Command::new("npm")
            .current_dir(&page)
            .args(["install", "--no-fund", "--no-audit"]))?;
    }
    let input = rules.join("hatch_web.wasm");
    let mut program = fs::read(target.join(TARGET).join("release/hatch_web.wasm"))?;
    if !how.is_empty() {
        program = modest(&program)?;
    }
    fs::write(&input, program)?;
    Bindgen::new()
        .input_path(&input)
        .bundler(true)?
        .typescript(false)
        .remove_name_section(true)
        .remove_producers_section(true)
        .generate(&rules)?;
    run(Command::new("npm")
        .current_dir(&page)
        .args(["run", "--silent", "check"]))?;
    run(Command::new("node")
        .current_dir(&page)
        .arg("build.mjs")
        .args(how))
}

/// The same program without the note that says which new features it uses. Then wasm-bindgen uses none either, and
/// the program can become JavaScript.
fn modest(program: &[u8]) -> Result<Vec<u8>> {
    let short = || "the program ends too early";
    let mut out = program.get(..8).ok_or_else(short)?.to_vec();
    let mut at = 8;
    while at < program.len() {
        let start = at;
        let kind = program[at];
        at += 1;
        let (mut size, mut shift) = (0_usize, 0);
        loop {
            let byte = *program.get(at).ok_or_else(short)?;
            at += 1;
            size |= usize::from(byte & 127) << shift;
            shift += 7;
            if byte < 128 {
                break;
            }
        }
        let content = program.get(at..at + size).ok_or_else(short)?;
        at += size;
        if kind != 0
            || !content
                .get(1..)
                .is_some_and(|c| c.starts_with(b"target_features"))
        {
            out.extend_from_slice(&program[start..at]);
        }
    }
    Ok(out)
}

fn run(command: &mut Command) -> Result {
    let status = command
        .status()
        .map_err(|error| format!("{command:?}: {error}"))?;
    if status.success() {
        Ok(())
    } else {
        Err(format!("{command:?} failed").into())
    }
}
