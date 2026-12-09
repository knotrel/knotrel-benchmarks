//! A small `--name value` command-line reader.

use std::collections::HashMap;
use std::str::FromStr;

/// Flags that take no value.
const FLAGS: &[&str] = &["no-follow"];

/// Parsed `--name value` pairs and value-less flags.
#[derive(Debug, Default)]
pub struct Args {
    values: HashMap<String, String>,
    flags: Vec<String>,
}

impl Args {
    /// Parses `items` (without the program name and subcommand).
    pub fn parse_from(items: impl IntoIterator<Item = String>) -> Result<Self, String> {
        let mut args = Self::default();
        let mut items = items.into_iter();
        while let Some(item) = items.next() {
            let name = item
                .strip_prefix("--")
                .ok_or_else(|| format!("unexpected argument {item:?}"))?
                .to_owned();
            if FLAGS.contains(&name.as_str()) {
                args.flags.push(name);
                continue;
            }
            let value = items
                .next()
                .ok_or_else(|| format!("--{name} needs a value"))?;
            if args.values.insert(name.clone(), value).is_some() {
                return Err(format!("--{name} given twice"));
            }
        }
        Ok(args)
    }

    /// The value of `--name`, required.
    pub fn get(&self, name: &str) -> Result<&str, String> {
        self.opt(name)
            .ok_or_else(|| format!("--{name} is required"))
    }

    /// The value of `--name`, if given.
    pub fn opt(&self, name: &str) -> Option<&str> {
        self.values.get(name).map(String::as_str)
    }

    /// Whether the flag `--name` is present.
    pub fn flag(&self, name: &str) -> bool {
        self.flags.iter().any(|flag| flag == name)
    }

    /// `--name` parsed, required.
    pub fn parse<T: FromStr>(&self, name: &str) -> Result<T, String> {
        let text = self.get(name)?;
        text.parse()
            .map_err(|_| format!("--{name}: cannot parse {text:?}"))
    }

    /// `--name` parsed, or `default`.
    pub fn parse_or<T: FromStr>(&self, name: &str, default: T) -> Result<T, String> {
        match self.opt(name) {
            Some(text) => text
                .parse()
                .map_err(|_| format!("--{name}: cannot parse {text:?}")),
            None => Ok(default),
        }
    }

    /// `--name` as a non-empty comma-separated list.
    pub fn list(&self, name: &str) -> Result<Vec<String>, String> {
        let items: Vec<String> = self
            .get(name)?
            .split(',')
            .map(str::trim)
            .filter(|item| !item.is_empty())
            .map(str::to_owned)
            .collect();
        if items.is_empty() {
            return Err(format!("--{name} is empty"));
        }
        Ok(items)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_values_and_flags() {
        let args =
            Args::parse_from(["--nodes", "a,b", "--no-follow", "--n", "5"].map(String::from))
                .unwrap();
        assert_eq!(args.list("nodes").unwrap(), ["a", "b"]);
        assert!(args.flag("no-follow"));
        assert_eq!(args.parse::<u64>("n").unwrap(), 5);
        assert!(args.get("missing").is_err());
        assert!(Args::parse_from(["--n"].map(String::from)).is_err());
    }
}
