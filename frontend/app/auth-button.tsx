"use client";

import { useWallet } from "@solana/wallet-adapter-react";
import { WalletMultiButton } from "@solana/wallet-adapter-react-ui";
import bs58 from "bs58";
import { useCallback } from "react";
import { api } from "@/lib/api";

export function SignInButton() {
  const { publicKey, signMessage } = useWallet();

  const signIn = useCallback(async () => {
    if (!publicKey || !signMessage) return;
    const wallet = publicKey.toBase58();
    const { message } = await api.challenge(wallet);
    const sig = await signMessage(new TextEncoder().encode(message));
    const sigB58 = bs58.encode(sig);
    const { token } = await api.verify(wallet, sigB58, message);
    window.localStorage.setItem("hypecast.jwt", token);
    window.location.reload();
  }, [publicKey, signMessage]);

  const hasToken = typeof window !== "undefined" && !!window.localStorage.getItem("hypecast.jwt");

  return (
    <div className="flex gap-2 items-center">
      <WalletMultiButton style={{ background: "#1d1d26", color: "#f4f4f5", borderRadius: 10 }} />
      {publicKey && !hasToken && (
        <button className="btn-primary" onClick={signIn}>
          Sign in
        </button>
      )}
    </div>
  );
}
