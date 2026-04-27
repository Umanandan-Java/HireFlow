import dotenv from "dotenv";
import axios from "axios";
import makeWASocket, { useMultiFileAuthState, DisconnectReason } from "@whiskeysockets/baileys";
import { extractJobFromMessage } from "./parser.js";

dotenv.config();

const BACKEND_URL = process.env.BACKEND_URL || "http://127.0.0.1:8000";
const ENABLE_WHATSAPP = process.env.ENABLE_WHATSAPP === "true";
const INGEST_API_KEY = process.env.INGEST_API_KEY || "";

async function postJob(job) {
  try {
    await axios.post(`${BACKEND_URL}/jobs/ingest`, job, {
      headers: INGEST_API_KEY ? { "X-API-Key": INGEST_API_KEY } : {}
    });
    console.log("WhatsApp job detected:", job.title);
  } catch (err) {
    console.log("Backend sync skipped:", err?.message);
  }
}

async function start() {
  if (!ENABLE_WHATSAPP) {
    console.log("WhatsApp service disabled. Set ENABLE_WHATSAPP=true to run Baileys listener.");
    return;
  }

  const { state, saveCreds } = await useMultiFileAuthState("auth_info");
  const socket = makeWASocket({ auth: state, printQRInTerminal: true });

  socket.ev.on("creds.update", saveCreds);
  socket.ev.on("messages.upsert", async (m) => {
    const first = m.messages?.[0];
    const text = first?.message?.conversation || first?.message?.extendedTextMessage?.text;
    if (!text) return;
    const parsed = extractJobFromMessage(text);
    if (parsed) await postJob(parsed);
  });

  socket.ev.on("connection.update", ({ connection, lastDisconnect }) => {
    if (connection === "close") {
      const shouldReconnect = lastDisconnect?.error?.output?.statusCode !== DisconnectReason.loggedOut;
      if (shouldReconnect) start();
    }
  });
}

start().catch((err) => console.error(err));
