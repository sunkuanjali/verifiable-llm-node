// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract InferenceVerifier {
    mapping(bytes32 => bool) public attested;
    event ReceiptVerified(bytes32 indexed receiptHash, address indexed signer);

    function verifyReceipt(
        bytes32 modelHash,
        bytes32 inputHash,
        bytes32 outputHash,
        bytes calldata sig
    ) external returns (address signer) {
        bytes32 receiptHash = sha256(abi.encodePacked(modelHash, ":", inputHash, ":", outputHash));
        bytes32 ethSigned = keccak256(abi.encodePacked("\x19Ethereum Signed Message:\n32", receiptHash));
        require(sig.length == 65, "invalid sig length");

        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly {
            r := calldataload(sig.offset)
            s := calldataload(add(sig.offset, 32))
            v := byte(0, calldataload(add(sig.offset, 64)))
        }
        if (v < 27) v += 27;
        signer = ecrecover(ethSigned, v, r, s);
        require(signer != address(0), "bad signature");

        attested[receiptHash] = true;
        emit ReceiptVerified(receiptHash, signer);
    }
}