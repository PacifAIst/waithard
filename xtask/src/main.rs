//! Builds Wait Hard. `cargo xtask web` makes the page in `dist`, `cargo xtask server` the handshake server, and
//! `cargo xtask build` both. `cargo xtask plain` makes a page for places that forbid `WebAssembly` and connections:
//! it has no matches for two. `cargo xtask pack` puts everything into `ready`, a folder that can go online without
//! Rust.

use std::error::Error;
use std::path::{Path, PathBuf};
use std::process::Command;
use std::{env, fs};

use wasm_bindgen_cli_support::Bindgen;

type Result<T = ()> = std::result::Result<T, Box<dyn Error>>;

const TARGET: &str = "wasm32-unknown-unknown";

/// The programs of a match for two: the connection, and the worker that holds the keys.
const TOGETHER: [&str; 2] = ["hatch-net", "tz-cipher"];

/// What Rust programs use, and every browser that can encrypt frames understands.
const FEATURES: [&str; 6] = [
    "--enable-bulk-memory",
    "--enable-multivalue",
    "--enable-mutable-globals",
    "--enable-nontrapping-float-to-int",
    "--enable-reference-types",
    "--enable-sign-ext",
];

fn main() -> Result {
    let root = Path::new(env!("CARGO_MANIFEST_DIR"))
        .parent()
        .ok_or("no project folder")?;
    match env::args().nth(1).as_deref() {
        Some("web") => web(root, &[]),
        Some("plain") => web(root, &["--plain"]),
        Some("server") => server(root),
        Some("build") => web(root, &[]).and_then(|()| server(root)),
        Some("pack") => web(root, &[])
            .and_then(|()| server(root))
            .and_then(|()| pack(root)),
        _ => Err("use: cargo xtask web | plain | server | build | pack".into()),
    }
}

/// The rules as `WebAssembly`, and around them the page with `web/build.mjs`.
fn web(root: &Path, how: &[&str]) -> Result {
    let together = if how.is_empty() { &TOGETHER[..] } else { &[] };
    run(Command::new(env!("CARGO"))
        .current_dir(root)
        .args(["build", "--release", "--target", TARGET, "-p", "hatch-web"])
        .args(together.iter().flat_map(|name| ["-p", name])))?;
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
    let net = root.join("build/net");
    fs::create_dir_all(&net)?;
    for name in together {
        connection(&target.join(TARGET).join("release"), name, &net, &page)?;
    }
    run(Command::new("npm")
        .current_dir(&page)
        .args(["run", "--silent", "check"]))?;
    run(Command::new("node")
        .current_dir(&page)
        .arg("build.mjs")
        .args(how))
}

/// One of the programs for a match for two. The page loads them only when somebody wants to play with a friend.
fn connection(from: &Path, name: &str, to: &Path, page: &Path) -> Result {
    let name = name.replace('-', "_");
    Bindgen::new()
        .input_path(from.join(&name).with_extension("wasm"))
        .web(true)?
        .omit_default_module_path(false)
        .typescript(false)
        .remove_name_section(true)
        .remove_producers_section(true)
        .generate(to)?;
    let program = to.join(format!("{name}_bg.wasm"));
    run(Command::new(page.join("node_modules/.bin/wasm-opt"))
        .args(["-O3", "-o"])
        .args([&program, &program])
        .args(FEATURES))?;
    println!("{name}: {} KB", fs::metadata(&program)?.len() / 1024);
    Ok(())
}

/// The handshake server, with Cloudflare's own build tool.
fn server(root: &Path) -> Result {
    let tool = "worker-build";
    if Command::new(tool).arg("--version").output().is_err() {
        run(Command::new(env!("CARGO")).args(["install", "--quiet", "--version", "0.9.0", tool]))?;
    }
    run(Command::new(tool)
        .arg("--release")
        .current_dir(root.join("crates/tz-signal")))
}

/// Everything that Cloudflare needs, already built.
fn pack(root: &Path) -> Result {
    let ready = root.join("ready");
    if ready.exists() {
        fs::remove_dir_all(&ready)?;
    }
    copy(&root.join("dist"), &ready.join("page"))?;
    fs::create_dir_all(ready.join("server"))?;
    for name in ["index.js", "index_bg.wasm"] {
        fs::copy(
            root.join("crates/tz-signal/build").join(name),
            ready.join("server").join(name),
        )?;
    }
    let settings = fs::read_to_string(root.join("wrangler.toml"))?
        .replace("crates/tz-signal/build/", "server/")
        .replace("directory = \"dist\"", "directory = \"page\"")
        .replace("[build]\ncommand = \"cargo xtask build\"\n\n", "");
    fs::write(ready.join("wrangler.toml"), settings)?;
    println!("{}", ready.display());
    Ok(())
}

fn copy(from: &Path, to: &Path) -> Result {
    fs::create_dir_all(to)?;
    for entry in fs::read_dir(from)? {
        let entry = entry?;
        let target = to.join(entry.file_name());
        if entry.file_type()?.is_dir() {
            copy(&entry.path(), &target)?;
        } else {
            fs::copy(entry.path(), target)?;
        }
    }
    Ok(())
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
