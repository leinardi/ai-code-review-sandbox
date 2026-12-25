// The reader of the settings.
use base64::prelude::*;

fn main() {
    let mut buffer = itoa::Buffer::new();
    println!("{}", BASE64_STANDARD.encode(buffer.format(42)));
}
