//! A minimal `--key value` argument parser (no dependency), shared by the `xcomp` subcommands.

use std::collections::BTreeMap;
use std::path::PathBuf;
use std::str::FromStr;

/// Parsed `--key value` and `--flag` arguments.
#[derive(Debug, Default)]
pub struct Args {
    values: BTreeMap<String, String>,
    used: std::cell::RefCell<std::collections::BTreeSet<String>>,
}

impl Args {
    /// Parses arguments; a `--key` followed by another `--key` or nothing is a flag (`"true"`).
    ///
    /// # Errors
    /// Returns an error for a positional argument or a repeated key.
    pub fn parse(args: impl IntoIterator<Item = String>) -> Result<Self, String> {
        let mut values = BTreeMap::new();
        let mut it = args.into_iter().peekable();
        while let Some(a) = it.next() {
            let key = a
                .strip_prefix("--")
                .ok_or_else(|| format!("unexpected argument {a}"))?
                .to_string();
            let value = match it.peek() {
                Some(v) if !v.starts_with("--") => it.next().expect("peeked"),
                _ => "true".to_string(),
            };
            if values.insert(key.clone(), value).is_some() {
                return Err(format!("--{key} given twice"));
            }
        }
        Ok(Self {
            values,
            used: Default::default(),
        })
    }

    /// The raw value of `key`.
    pub fn get(&self, key: &str) -> Option<&str> {
        self.used.borrow_mut().insert(key.to_string());
        self.values.get(key).map(String::as_str)
    }

    /// A required value.
    ///
    /// # Errors
    /// Returns an error if it is missing or does not parse.
    pub fn req<T: FromStr>(&self, key: &str) -> Result<T, String> {
        let v = self.get(key).ok_or_else(|| format!("missing --{key}"))?;
        v.parse().map_err(|_| format!("invalid --{key} {v}"))
    }

    /// An optional value with a default.
    ///
    /// # Errors
    /// Returns an error if it does not parse.
    pub fn opt<T: FromStr>(&self, key: &str, default: T) -> Result<T, String> {
        match self.get(key) {
            None => Ok(default),
            Some(v) => v.parse().map_err(|_| format!("invalid --{key} {v}")),
        }
    }

    /// A required path.
    ///
    /// # Errors
    /// Returns an error if it is missing.
    pub fn path(&self, key: &str) -> Result<PathBuf, String> {
        self.get(key)
            .map(PathBuf::from)
            .ok_or_else(|| format!("missing --{key}"))
    }

    /// Whether a flag is set.
    pub fn flag(&self, key: &str) -> bool {
        self.get(key) == Some("true")
    }

    /// Fails on keys never read, so a typo is not silently ignored.
    ///
    /// # Errors
    /// Returns the unknown keys.
    pub fn finish(&self) -> Result<(), String> {
        let used = self.used.borrow();
        let unknown: Vec<&String> = self.values.keys().filter(|k| !used.contains(*k)).collect();
        if unknown.is_empty() {
            Ok(())
        } else {
            Err(format!("unknown arguments: {unknown:?}"))
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_values_flags_and_rejects_unknown() {
        let a = Args::parse(["--n", "10", "--check", "--out", "x"].map(String::from)).unwrap();
        assert_eq!(a.req::<u32>("n").unwrap(), 10);
        assert!(a.flag("check"));
        assert!(a.finish().is_err());
        assert_eq!(a.path("out").unwrap(), PathBuf::from("x"));
        assert!(a.finish().is_ok());
        assert!(Args::parse(["x".to_string()]).is_err());
        assert!(Args::parse(["--a", "1", "--a", "2"].map(String::from)).is_err());
    }
}
