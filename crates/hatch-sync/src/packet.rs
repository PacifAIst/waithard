//! What travels between the two computers, sixty times per second and without any promise that it arrives.
//!
//! ```text
//! [first tick 4][ticks that arrived 4][tick now 4][how far ahead 2][compared tick 4][fingerprint 4]
//! then for each tick: [ahead 1][side 1][buttons 1][emote 1][turn 2][tilt 2]
//! ```

use hatch_rules::Keys;

const HEAD: usize = 22;
const ONE: usize = 8;
/// More ticks than this never wait for an answer, because both would have stopped long before.
const MOST: usize = 120;

/// The keys of the last ticks, and what helps to keep both computers together.
#[derive(Clone, Debug, PartialEq)]
pub struct Packet {
    /// The tick that the first keys belong to.
    pub from: u32,
    /// How many ticks of the receiver have arrived.
    pub has: u32,
    /// Where the sender is.
    pub tick: u32,
    /// By how many ticks the sender seems to be ahead, as seen from there.
    pub ahead: f32,
    /// A tick, and the fingerprint of the sender's game at that time.
    pub print: (u32, u32),
    /// One for each tick.
    pub keys: Vec<Keys>,
}

impl Packet {
    /// As bytes.
    pub fn write(&self) -> Vec<u8> {
        let mut out = Vec::with_capacity(HEAD + ONE * self.keys.len());
        for number in [self.from, self.has, self.tick] {
            out.extend_from_slice(&number.to_le_bytes());
        }
        out.extend_from_slice(&((self.ahead * 100.0) as i16).to_le_bytes());
        for number in [self.print.0, self.print.1] {
            out.extend_from_slice(&number.to_le_bytes());
        }
        for keys in self.keys.iter().take(MOST) {
            let buttons = [keys.run, keys.using, keys.grab, keys.throw, keys.stomp];
            let buttons = buttons
                .iter()
                .enumerate()
                .fold(0, |all, (i, down)| all | u8::from(*down) << i);
            out.extend_from_slice(&[keys.ahead as u8, keys.side as u8, buttons, keys.emote]);
            out.extend_from_slice(&keys.turn.to_le_bytes());
            out.extend_from_slice(&keys.tilt.to_le_bytes());
        }
        out
    }

    /// Reads one, if it is one.
    pub fn read(bytes: &[u8]) -> Option<Self> {
        let (head, rest) = bytes.split_at_checked(HEAD)?;
        if rest.len() % ONE != 0 || rest.len() > MOST * ONE {
            return None;
        }
        let number = |at: usize| Some(u32::from_le_bytes(head.get(at..at + 4)?.try_into().ok()?));
        let keys = rest.as_chunks::<ONE>().0.iter().map(|b| {
            let down = |bit: u8| b[2] & 1 << bit != 0;
            Keys {
                // A changed page could send other numbers, to run faster
                ahead: (b[0] as i8).signum(),
                side: (b[1] as i8).signum(),
                run: down(0),
                using: down(1),
                grab: down(2),
                throw: down(3),
                stomp: down(4),
                emote: b[3],
                turn: u16::from_le_bytes([b[4], b[5]]),
                tilt: i16::from_le_bytes([b[6], b[7]]),
            }
        });
        Some(Self {
            from: number(0)?,
            has: number(4)?,
            tick: number(8)?,
            ahead: f32::from(i16::from_le_bytes([head[12], head[13]])) / 100.0,
            print: (number(14)?, number(18)?),
            keys: keys.collect(),
        })
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn everything_comes_out_as_it_went_in() {
        let keys = Keys {
            ahead: -1,
            side: 1,
            run: true,
            using: false,
            grab: true,
            throw: true,
            stomp: true,
            emote: 5,
            turn: 65_535,
            tilt: -4_000,
        };
        let packet = Packet {
            from: 70_000,
            has: 69_990,
            tick: 70_003,
            ahead: -2.5,
            print: (69_960, 0xfedc_ba98),
            keys: vec![Keys::default(), keys, keys],
        };
        assert_eq!(Packet::read(&packet.write()), Some(packet));
    }

    #[test]
    fn noise_is_refused() {
        for bytes in [&[][..], &[0; 5], &[0; HEAD + 3], &[1; HEAD + ONE * 200]] {
            assert_eq!(Packet::read(bytes), None);
        }
    }
}
