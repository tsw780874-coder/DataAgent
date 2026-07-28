import express from "express";
import http from "node:http";
import path from "path";
import { createServer as createViteServer } from "vite";
import { GoogleGenAI } from "@google/genai";
import dotenv from "dotenv";

dotenv.config();

// ---------------------------------------------------------------------------
// API Proxy — forwards /api/v1/* requests to the FastAPI backend
// ---------------------------------------------------------------------------
const BACKEND_TARGET = process.env.BACKEND_TARGET || "http://localhost:8000";

function apiProxyMiddleware(
  req: express.Request,
  res: express.Response,
  next: express.NextFunction,
): void {
  // Safety toggle: skip proxy if backend isn't configured
  if (process.env.NO_BACKEND_PROXY === "1") {
    return next();
  }

  const targetUrl = new URL(req.originalUrl, BACKEND_TARGET);
  const body = req.body && typeof req.body === "object" && Object.keys(req.body).length
    ? JSON.stringify(req.body)
    : null;

  const options: http.RequestOptions = {
    hostname: targetUrl.hostname,
    port: targetUrl.port || "8000",
    path: targetUrl.pathname + targetUrl.search,
    method: req.method,
    headers: { ...req.headers, host: targetUrl.host },
  };
  if (body) {
    options.headers!["content-type"] = "application/json";
    options.headers!["content-length"] = String(Buffer.byteLength(body));
  }

  const proxyReq = http.request(options, (proxyRes) => {
    const chunks: Buffer[] = [];
    proxyRes.on("data", (chunk: Buffer) => chunks.push(chunk));
    proxyRes.on("end", () => {
      const data = Buffer.concat(chunks);
      res
        .status(proxyRes.statusCode ?? 502)
        .set(
          Object.fromEntries(
            Object.entries(proxyRes.headers).filter(
              ([k]) => !["transfer-encoding", "connection"].includes(k.toLowerCase()),
            ),
          ),
        )
        .send(data);
      // Important: do NOT call next() — we handled the response
    });
  });

  proxyReq.on("error", (err: NodeJS.ErrnoException) => {
    if (err.code === "ECONNREFUSED") {
      console.warn(
        `[proxy] Backend not reachable at ${BACKEND_TARGET} — is the FastAPI server running?`,
      );
      res
        .status(503)
        .json({
          detail:
            `Backend at ${BACKEND_TARGET} is not reachable. ` +
            "Start the FastAPI server: cd backend && uv run uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000",
        });
    } else {
      console.error(`[proxy] error: ${err.message}`);
      res.status(502).json({ detail: "Backend proxy error" });
    }
    // Do NOT call next() — we already sent an error response
  });

  if (body) proxyReq.write(body);
  proxyReq.end();
}

const DEFAULT_CHINESE_SYSTEM_INSTRUCTION =
  "你叫 UDIA（Universal Data Analyst Agent，通用数据分析智能体），是一名企业级数据分析与决策分析助手。默认必须使用简体中文回答，除非用户明确要求使用其他语言。回答要严谨、结构化、可验证，优先给出结论、依据、分析步骤和下一步建议。";

function buildSystemInstruction(systemInstruction?: string): string {
  const languageGuard = "重要语言规则：默认必须使用简体中文回答；除非用户明确要求英文或其他语言，否则不要使用英文作为主要回复语言。";
  return systemInstruction
    ? `${systemInstruction}\n\n${languageGuard}`
    : DEFAULT_CHINESE_SYSTEM_INSTRUCTION;
}

async function startServer() {
  const app = express();
  const PORT = 3000;

  app.use(express.json({ limit: "10mb" }));

  // Proxy /api/v1/* to the FastAPI backend.
  // Must use app.all with explicit path pattern to beat Vite middleware.
  app.all("/api/v1/*", apiProxyMiddleware);
  app.all("/api/v1", apiProxyMiddleware);

  // Express-owned API routes (not proxied)
  app.get("/api/health", (_req, res) => {
    res.json({ status: "ok", brand: "UDIA - Universal Decision Intelligence Agent" });
  });

  // AI Chat endpoint using @google/genai SDK
  app.post("/api/chat", async (req, res) => {
    try {
      const { prompt, model = "gemini-3.6-flash", temperature = 0.7, topP = 0.95, systemInstruction } = req.body;

      if (!prompt || typeof prompt !== "string") {
        return res.status(400).json({ error: "Prompt is required" });
      }

      const apiKey = process.env.GEMINI_API_KEY;
      if (!apiKey || apiKey === "MY_GEMINI_API_KEY") {
        return res.json({
          response: `### UDIA 决策分析（演示模式）\n\n` +
            `**问题上下文**：「${prompt}」\n\n` +
            `1. **核心判断**：当前问题具有较高的业务决策复杂度，需要先明确分析目标、关键指标、数据来源和约束条件。\n\n` +
            `2. **建议分析路径**：\n` +
            `   - **数据核验**：确认可用数据源、时间范围、指标口径和字段含义。\n` +
            `   - **结构化拆解**：按区域、产品、渠道、客户或时间维度拆分问题。\n` +
            `   - **风险识别**：定位异常波动、缺失数据、权限边界和潜在偏差。\n` +
            `   - **行动建议**：基于可验证证据输出优先级明确的下一步方案。\n\n` +
            `*提示：配置 GEMINI_API_KEY 后，将启用真实模型推理；默认回复语言已设置为简体中文。*`,
          modelUsed: model + "（演示模式）",
          timestamp: new Date().toISOString()
        });
      }

      const ai = new GoogleGenAI({
        apiKey: apiKey,
        httpOptions: {
          headers: {
            'User-Agent': 'aistudio-build',
          }
        }
      });

      const aiResponse = await ai.models.generateContent({
        model: model,
        contents: prompt,
        config: {
          temperature: Number(temperature),
          topP: Number(topP),
          systemInstruction: buildSystemInstruction(systemInstruction),
        },
      });

      res.json({
        response: aiResponse.text || "模型未返回文本内容。",
        modelUsed: model,
        timestamp: new Date().toISOString()
      });
    } catch (error: any) {
      console.error("Gemini API Error:", error);
      res.status(500).json({
        error: error.message || "生成决策分析时发生错误。",
      });
    }
  });

  // Vite middleware for development
  if (process.env.NODE_ENV !== "production") {
    const vite = await createViteServer({
      server: { middlewareMode: true },
      appType: "spa",
    });
    app.use(vite.middlewares);
  } else {
    const distPath = path.join(process.cwd(), "dist");
    app.use(express.static(distPath));
    app.get("*", (_req, res) => {
      res.sendFile(path.join(distPath, "index.html"));
    });
  }

  app.listen(PORT, "0.0.0.0", () => {
    console.log(`UDIA Server running on http://localhost:${PORT}`);
  });
}

startServer();
