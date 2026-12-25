//! Turns `config.toml` and the walls of the cabin into constants, so that no number stands in the code.

use std::fmt::Write;
use std::{env, error::Error, fs, path::Path};

use toml::{Table, Value};

/// The sections that the rules use so far. Every number in them becomes a constant.
const SECTIONS: [&str; 3] = ["move", "camera", "net"];

fn main() -> Result<(), Box<dyn Error>> {
    let here = env::var("CARGO_MANIFEST_DIR")?;
    let (config, cabin) = (
        Path::new(&here).join("../../config.toml"),
        Path::new(&here).join("cabin.toml"),
    );
    println!("cargo:rerun-if-changed={}", config.display());
    println!("cargo:rerun-if-changed={}", cabin.display());
    let config: Table = fs::read_to_string(config)?.parse()?;
    let cabin: Table = fs::read_to_string(cabin)?.parse()?;
    let mut out = String::new();
    for section in SECTIONS {
        let Some(Value::Table(all)) = config.get(section) else {
            return Err(format!("config.toml has no [{section}]").into());
        };
        let name = if section == "move" {
            "walking"
        } else {
            section
        };
        writeln!(
            out,
            "/// `[{section}]` of `config.toml`.\npub mod {name} {{"
        )?;
        for (key, value) in all {
            if let Some(n) = number(value) {
                writeln!(
                    out,
                    "    /// `{key}`\n    pub const {}: f32 = {n:?};",
                    key.to_uppercase()
                )?;
            }
        }
        writeln!(out, "}}")?;
    }
    let list = |value: &Value| -> Vec<f32> {
        value
            .as_array()
            .map(|all| all.iter().filter_map(number).collect())
            .unwrap_or_default()
    };
    let room = list(&cabin["room"]);
    writeln!(
        out,
        "/// Half the length, half the width, and the height of the cabin.\npub const ROOM: [f32; 3] = {room:?};"
    )?;
    let solid: Vec<Vec<f32>> = cabin["solid"]
        .as_array()
        .map(|all| all.iter().map(list).collect())
        .unwrap_or_default();
    writeln!(
        out,
        "/// What nobody walks through: x from and to, z from and to, how high.\npub const SOLID: [[f32; 5]; {}] = {solid:?};",
        solid.len()
    )?;
    writeln!(out, "/// Places in the cabin.\npub mod spots {{")?;
    if let Value::Table(spots) = &cabin["spots"] {
        for (key, value) in spots {
            writeln!(
                out,
                "    /// `{key}`\n    pub const {}: [f32; 2] = {:?};",
                key.to_uppercase(),
                list(value)
            )?;
        }
    }
    writeln!(out, "}}")?;
    fs::write(Path::new(&env::var("OUT_DIR")?).join("numbers.rs"), out)?;
    Ok(())
}

#[allow(clippy::cast_possible_truncation, clippy::cast_precision_loss)]
fn number(value: &Value) -> Option<f32> {
    value
        .as_float()
        .map(|n| n as f32)
        .or_else(|| value.as_integer().map(|n| n as f32))
}
