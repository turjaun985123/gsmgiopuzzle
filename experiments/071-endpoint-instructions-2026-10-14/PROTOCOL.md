# Endpoint body experiment — fixed scope before execution

Date: 2026-10-14. No candidate material leaves this workspace.

Primary extraction is inherited from the independently checked snapshot 070:
LEAD91 first occurrences -> DBIFHCEGA; full-period Bifid decode of TAIL570;
one-based even positions -> 285 letters. Reverse the entire rail, remove its
literal ten-letter suffix SHAKMODEST. No I/O deletion or further trimming.

The remaining body is 275 symbols. Test positional base25 with exactly two
alphabets: ABCDEFGHIKLMNOPQRSTUVWXYZ and DBIFHCEGAKLMNOPQRSTUVWXYZ; exactly
two directions: original body and reverse body. Convert each integer to its
minimal big-endian bytes, and verify fixed-width 275-digit inverse conversion.
No little-endian, arbitrary alphabet, salt, offset or bit permutation search.

Keys: SHA256 of KMODEST, MODEST, BEMODEST, each upper and lower case. The last
word is a secondary, fitted interpretation, flagged separately in all results.
AES256 framing: ECB over all 160 bytes; CBC zero IV over all bytes; first16
as IV and remaining144 as ciphertext; last16 as IV and preceding144 as ciphertext.
This is 4 ciphertexts x 6 keys x 4 framings = 96 decryptions. No EVP derivation
is imposed on these unframed bytes; none has an OpenSSL Salted__ header.

Check strict PKCS#7 padding independently of content. Record entire raw outputs
offline, printable fraction and known structured-format signatures. Sustained
printable means at least90% printable ASCII/tab/newline/CR over at least64 bytes;
JSON and known magic formats are separate diagnostics. Padding alone is not a
discovery. Check exact prize and open-door gates on the oracle's fixed raw and,
where applicable, unpadded plaintext readings: first32, last32, SHA256(full),
SHA256(first64), and explicitly formatted hex/WIF.

Also check each of the four byte strings and the two body text orientations
as materials with snapshot069's byte-preserving oracle on small, p32 and Cosmic.
Check the five aligned 32-byte blocks of each ciphertext as raw scalars only.
Do not claim these finite readings exhaust all onward transforms.

Validation: NIST AES256 ECB/CBC single-block fixtures, cryptography versus
PyCryptodome for every decryption, four planted framing examples, exact
compressed/uncompressed address gates on an independently computed control,
base25 inverse conversion, unchanged primary/snapshot hashes. Quantify the
baseline probability of160 bytes for uniform275-digit base25 strings; the
four encodings are correlated and must not be treated as four confirmations.

Stop this family if there is no exact gate or sustained structure. Further
work must use a different explicit relation supplied by the primary streams.
