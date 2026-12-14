fn word_count(text: &str) -> usize {
    text.split_whitespace().count()
}

fn main() {
    assert_eq!(word_count(""), 0);
    assert_eq!(word_count("rust"), 1);
    assert_eq!(word_count("fast   and   safe"), 3);
    assert_eq!(word_count("  leading and trailing  "), 3);
    println!("word_count passed 4 checks");
}
