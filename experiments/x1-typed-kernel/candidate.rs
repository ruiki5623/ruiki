// EXPERIMENTAL DRAFT: not yet compiled or executed in the research environment.
// std only. Build: rustc --edition=2021 -O candidate.rs -o candidate
use std::collections::HashMap;
use std::time::Instant;

type Leaf = (i64, i64); // (type, value)
type Token = (i64, i64, i64); // (tag, type, literal or binding index)
type Binding = (Leaf, Leaf);
type Case = (Vec<Leaf>, Vec<Leaf>);

fn generalize(left: &[Leaf], right: &[Leaf]) -> Result<(Vec<Token>, Vec<Binding>), &'static str> {
    if left.len() != right.len() { return Err("arity"); }
    let mut tokens = Vec::new();
    let mut bindings = Vec::new();
    let mut seen = HashMap::new();
    for (&a, &b) in left.iter().zip(right.iter()) {
        if a.0 != b.0 { return Err("type"); }
        if a == b { tokens.push((0, a.0, a.1)); }
        else {
            let key = (a, b);
            let idx = *seen.entry(key).or_insert_with(|| {
                let idx = bindings.len() as i64;
                bindings.push(key);
                idx
            });
            tokens.push((1, a.0, idx));
        }
    }
    Ok((tokens, bindings))
}

fn expand(tokens: &[Token], bindings: &[Binding], side: usize) -> Vec<Leaf> {
    tokens.iter().map(|&(tag, kind, value)| {
        if tag == 0 { (kind, value) }
        else if side == 0 { bindings[value as usize].0 }
        else { bindings[value as usize].1 }
    }).collect()
}

fn fixture(i: i64) -> Case {
    let (a, b) = (i % 997, i % 991 + 1000);
    (vec![(0,a),(0,a),(1,2),(0,3)], vec![(0,b),(0,b),(1,2),(0,4)])
}

fn run(cases: &[Case]) -> i64 {
    let mut checksum = 0;
    for (left, right) in cases {
        let (tokens, bindings) = generalize(left, right).expect("valid fixture");
        assert_eq!(expand(&tokens, &bindings, 0).as_slice(), left.as_slice());
        assert_eq!(expand(&tokens, &bindings, 1).as_slice(), right.as_slice());
        assert_eq!(tokens[0], tokens[1]);
        assert_eq!(bindings.len(), 2);
        checksum += bindings.len() as i64 + tokens.iter().map(|&(tag,kind,value)| tag+kind+value).sum::<i64>();
    }
    checksum
}

fn main() {
    assert!(generalize(&[(0,1)], &[(1,1)]).is_err());
    assert!(generalize(&[], &[(0,1)]).is_err());
    let cases: Vec<Case> = (0..50_000).map(fixture).collect();
    let expected = run(&cases);
    assert_eq!(expected, 450_000);
    let mut timings = Vec::new();
    for _ in 0..5 {
        let start = Instant::now();
        assert_eq!(run(std::hint::black_box(&cases)), expected);
        timings.push(start.elapsed().as_secs_f64()*1000.0);
    }
    let mut sorted = timings.clone();
    sorted.sort_by(f64::total_cmp);
    println!("{{\"cases\":50000,\"round_trip_checks_per_run\":100000,\"invalid_inputs_rejected\":2,\"checksum\":{},\"median_ms\":{:.3},\"samples_ms\":{:?}}}", expected, sorted[2], timings);
}
