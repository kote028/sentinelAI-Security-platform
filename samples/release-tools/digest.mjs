#!/usr/bin/env node
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
const image = await readFile(new URL("../identity.elf", import.meta.url));
console.log(createHash("sha256").update(image).digest("hex"));
