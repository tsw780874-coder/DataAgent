import assert from 'node:assert/strict';
import test from 'node:test';
import { createServer } from 'vite';

test('formatApiErrorDetail renders FastAPI validation errors as readable field messages', async () => {
  const vite = await createServer({
    appType: 'custom',
    server: { middlewareMode: true },
  });
  const { formatApiErrorDetail } = await vite.ssrLoadModule('/frontend/api/apiClient.ts');

  try {
    const detail = formatApiErrorDetail(
      {
        detail: [
          {
            type: 'bool_parsing',
            loc: ['body', 'allow_online_search'],
            msg: 'Input should be a valid boolean',
            input: 'yes',
          },
          {
            type: 'string_too_short',
            loc: ['body', 'question'],
            msg: 'String should have at least 1 character',
            input: '',
          },
        ],
      },
      'fallback',
    );

    assert.equal(
      detail,
      'body.allow_online_search: Input should be a valid boolean; body.question: String should have at least 1 character',
    );
  } finally {
    await vite.close();
  }
});
