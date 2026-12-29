//! DSW1 is a bounded, single-viewport BGRA stream. Decode before committing any state.
use alloc::{string::String, vec::Vec};
pub const WIDTH: usize = 1024;
pub const HEIGHT: usize = 512;
pub struct Update {
    pub id: u32,
    pub url: String,
    pub title: String,
    pub pixels: Option<Vec<u8>>,
}
pub fn decode(bytes: &[u8], previous: Option<u32>) -> Option<Update> {
    if bytes.get(..4)? != b"DSW1" || bytes.len() > 1024 * 1024 {
        return None;
    }
    let id = u32::from_le_bytes(bytes.get(4..8)?.try_into().ok()?);
    let len = u16::from_le_bytes(bytes.get(8..10)?.try_into().ok()?) as usize;
    let size = u16::from_le_bytes(bytes.get(10..12)?.try_into().ok()?) as usize;
    if len > 512 || size > 384 {
        return None;
    }
    let url = core::str::from_utf8(bytes.get(12..12 + len)?).ok()?;
    if !(url.starts_with("https://") || url.starts_with("http://"))
        || url.chars().any(|c| c.is_control() || c.is_whitespace())
    {
        return None;
    }
    let title = core::str::from_utf8(bytes.get(12 + len..12 + len + size)?).ok()?;
    let encoded = &bytes[12 + len + size..];
    let pixels = if encoded.is_empty() && previous == Some(id) {
        None
    } else {
        let data =
            miniz_oxide::inflate::decompress_to_vec_zlib_with_limit(encoded, WIDTH * HEIGHT * 4)
                .ok()?;
        if data.len() != WIDTH * HEIGHT * 4 {
            return None;
        }
        Some(data)
    };
    Some(Update {
        id,
        url: url.into(),
        title: title.chars().filter(|c| !c.is_control()).collect(),
        pixels,
    })
}
