import assert from 'node:assert/strict';
import test from 'node:test';
import { createServer } from 'vite';

test('runStream uses the access token stored by authStorage', async () => {
  const vite = await createServer({
    appType: 'custom',
    server: { middlewareMode: true },
  });
  const { universalAnalysisApi } = await vite.ssrLoadModule('/frontend/api/universalAnalysisApi.ts');

  const values = new Map<string, string>([
    ['dataagent.access_token', 'stored-access-token'],
    ['dataagent.refresh_token', 'stored-refresh-token'],
  ]);
  Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: {
      getItem: (key: string) => values.get(key) ?? null,
      setItem: (key: string, value: string) => values.set(key, value),
      removeItem: (key: string) => values.delete(key),
    },
  });

  let authorization = '';
  Object.defineProperty(globalThis, 'fetch', {
    configurable: true,
    value: async (_input: RequestInfo | URL, init?: RequestInit) => {
      authorization = new Headers(init?.headers).get('Authorization') ?? '';
      return new Response('event: result\ndata: {"question":"test"}\n\n', {
        status: 200,
        headers: { 'Content-Type': 'text/event-stream' },
      });
    },
  });

  try {
    await new Promise<void>((resolve, reject) => {
      universalAnalysisApi.runStream(
        { question: 'test', allow_online_search: true },
        (event: string) => {
          if (event === 'result') resolve();
        },
        reject,
      );
    });

    assert.equal(authorization, 'Bearer stored-access-token');
  } finally {
    await vite.close();
  }
});

test('runStream reports non-OK JSON responses as ApiError payloads', async () => {
  const vite = await createServer({
    appType: 'custom',
    server: { middlewareMode: true },
  });
  const { universalAnalysisApi } = await vite.ssrLoadModule('/frontend/api/universalAnalysisApi.ts');
  const { ApiError } = await vite.ssrLoadModule('/frontend/api/apiClient.ts');

  Object.defineProperty(globalThis, 'localStorage', {
    configurable: true,
    value: {
      getItem: () => null,
      setItem: () => undefined,
      removeItem: () => undefined,
    },
  });

  Object.defineProperty(globalThis, 'fetch', {
    configurable: true,
    value: async () => new Response(
      JSON.stringify({
        detail: [
          {
            loc: ['body', 'allow_online_search'],
            msg: 'Input should be a valid boolean',
          },
        ],
      }),
      {
        status: 422,
        headers: { 'Content-Type': 'application/json' },
      },
    ),
  });

  try {
    await assert.rejects(
      new Promise<void>((resolve, reject) => {
        universalAnalysisApi.runStream(
          { question: 'test', allow_online_search: true },
          () => resolve(),
          reject,
        );
      }),
      (error: unknown) => {
        assert.equal(error instanceof ApiError, true);
        assert.equal((error as InstanceType<typeof ApiError>).status, 422);
        assert.deepEqual((error as InstanceType<typeof ApiError>).payload, {
          detail: [
            {
              loc: ['body', 'allow_online_search'],
              msg: 'Input should be a valid boolean',
            },
          ],
        });
        return true;
      },
    );
  } finally {
    await vite.close();
  }
});
