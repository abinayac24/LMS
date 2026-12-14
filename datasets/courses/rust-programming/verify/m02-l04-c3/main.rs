fn satisfies_caret(version: (u64, u64, u64), req: (u64, u64, u64)) -> bool {
    let compatible = if req.0 > 0 {
        version.0 == req.0
    } else {
        version.0 == 0 && version.1 == req.1
    };
    compatible && version >= req
}

fn main() {
    let checks = [
        ((1, 4, 0), (1, 2, 3)),
        ((2, 0, 0), (1, 2, 3)),
        ((1, 2, 2), (1, 2, 3)),
        ((0, 8, 5), (0, 8, 0)),
        ((0, 9, 0), (0, 8, 0)),
    ];
    for (v, r) in checks {
        println!("{}.{}.{} matches ^{}.{}.{}: {}", v.0, v.1, v.2, r.0, r.1, r.2, satisfies_caret(v, r));
    }
}
