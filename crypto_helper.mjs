import crypto from 'node:crypto';
import fs from 'node:fs';

const mode = process.argv[2]; // 'encrypt' | 'verify'
const passphrase = process.env.BLOG_PASSPHRASE || '';
const ITERATIONS = 250000;

if (!passphrase) {
  console.error('Missing BLOG_PASSPHRASE env var');
  process.exit(1);
}

const input = fs.readFileSync(0, 'utf8');

if (mode === 'encrypt') {
  const salt = crypto.randomBytes(16);
  const iv = crypto.randomBytes(12);
  const key = crypto.pbkdf2Sync(Buffer.from(passphrase, 'utf8'), salt, ITERATIONS, 32, 'sha256');
  const cipher = crypto.createCipheriv('aes-256-gcm', key, iv);
  const enc = Buffer.concat([cipher.update(input, 'utf8'), cipher.final()]);
  const tag = cipher.getAuthTag();
  // Web Crypto AES-GCM expects ciphertext || 16-byte authTag concatenated
  const combined = Buffer.concat([enc, tag]);
  const envelope = {
    encrypted: true,
    alg: 'AES-256-GCM',
    kdf: 'PBKDF2-SHA256',
    iterations: ITERATIONS,
    salt: salt.toString('base64'),
    iv: iv.toString('base64'),
    ct: combined.toString('base64'),
  };
  process.stdout.write(JSON.stringify(envelope));
} else if (mode === 'verify') {
  // Verify using browser-identical Web Crypto API (globalThis.crypto.subtle)
  const env = JSON.parse(input);
  const enc = new TextEncoder();
  const keyMaterial = await globalThis.crypto.subtle.importKey(
    'raw',
    enc.encode(passphrase),
    'PBKDF2',
    false,
    ['deriveKey']
  );
  const key = await globalThis.crypto.subtle.deriveKey(
    {
      name: 'PBKDF2',
      salt: Buffer.from(env.salt, 'base64'),
      iterations: env.iterations || ITERATIONS,
      hash: 'SHA-256',
    },
    keyMaterial,
    { name: 'AES-GCM', length: 256 },
    false,
    ['decrypt']
  );
  const plainBuf = await globalThis.crypto.subtle.decrypt(
    { name: 'AES-GCM', iv: Buffer.from(env.iv, 'base64') },
    key,
    Buffer.from(env.ct, 'base64')
  );
  const parsed = JSON.parse(new TextDecoder().decode(plainBuf));
  process.stdout.write(JSON.stringify({ ok: true, count: parsed.length }));
} else {
  console.error('Usage: node crypto_helper.mjs encrypt|verify');
  process.exit(1);
}
