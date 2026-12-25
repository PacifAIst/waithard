//! Turns `config.toml`, the sizes from `people.toml` and the walls of the cabin into constants, so that no number
//! stands in the code.

use std::fmt::Write;
use std::{env, error::Error, fs, path::Path};

use toml::{Table, Value};

fn main() -> Result<(), Box<dyn Error>> {
    let here = env::var("CARGO_MANIFEST_DIR")?;
    let here = Path::new(&here);
    let read = |file: &str| -> Result<Table, Box<dyn Error>> {
        let file = here.join(file);
        println!("cargo:rerun-if-changed={}", file.display());
        Ok(fs::read_to_string(file)?.parse()?)
    };
    let (config, people, cabin) = (
        read("../../config.toml")?,
        read("../../people.toml")?,
        read("cabin.toml")?,
    );
    let mut out = String::new();
    section(&mut out, &config, 0)?;
    let sizes: Vec<f32> = people["person"].as_array().map_or_default(|all| {
        all.iter()
            .filter_map(|p| p.get("size").and_then(number))
            .collect()
    });
    writeln!(
        out,
        "/// How tall the people are, in the order of `people.toml`.\npub const SIZES: [f32; {}] = {sizes:?};",
        sizes.len()
    )?;
    let list = |value: &Value| -> Vec<f32> {
        value
            .as_array()
            .map_or_default(|all| all.iter().filter_map(number).collect())
    };
    writeln!(
        out,
        "/// Half the length, half the width, and the height of the cabin.\npub const ROOM: [f32; 3] = {:?};",
        list(&cabin["room"])
    )?;
    let solid: Vec<Vec<f32>> = cabin["solid"]
        .as_array()
        .map_or_default(|all| all.iter().map(list).collect());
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

/// Every number becomes a constant, every pair of numbers an array, and every section a module.
fn section(out: &mut String, all: &Table, deep: usize) -> Result<(), std::fmt::Error> {
    let pad = "    ".repeat(deep);
    for (key, value) in all {
        // Two sections have names that Rust keeps for itself
        let name = match key.as_str() {
            "move" => "walking",
            "match" => "whole",
            other => other,
        };
        let big = key.to_uppercase();
        match value {
            Value::Table(more) => {
                writeln!(out, "{pad}/// `[{key}]`\n{pad}pub mod {name} {{")?;
                section(out, more, deep + 1)?;
                writeln!(out, "{pad}}}")?;
            }
            Value::Array(pair) if pair.len() == 2 && pair.iter().all(|n| number(n).is_some()) => {
                let pair: Vec<f32> = pair.iter().filter_map(number).collect();
                writeln!(
                    out,
                    "{pad}/// `{key}`\n{pad}pub const {big}: [f32; 2] = {pair:?};"
                )?;
            }
            _ => {
                if let Some(n) = number(value) {
                    writeln!(out, "{pad}/// `{key}`\n{pad}pub const {big}: f32 = {n:?};")?;
                }
            }
        }
    }
    Ok(())
}

#[allow(clippy::cast_possible_truncation, clippy::cast_precision_loss)]
fn number(value: &Value) -> Option<f32> {
    value
        .as_float()
        .map(|n| n as f32)
        .or_else(|| value.as_integer().map(|n| n as f32))
}
