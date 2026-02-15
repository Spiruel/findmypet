import { serve } from '@hono/node-server';
import { createApp } from './app.js';
import { loadConfig } from './config.js';
import { PetRepository } from './db/repository.js';
import { HttpMlClient } from './services/mlClient.js';
import { createStorageService } from './services/storage.js';

const config = loadConfig();
const repo = new PetRepository(config.databasePath);
const storage = createStorageService(config.r2, config.localUploadDir);
const mlClient = new HttpMlClient(config.mlServiceUrl, config.mlTimeoutMs);

const app = createApp({ repo, storage, mlClient, config });

const server = serve(
  {
    fetch: app.fetch,
    port: config.port,
  },
  (info) => {
    console.log(
      `[FindMyPet BFF] Listening on http://localhost:${info.port} (storage=${storage.mode}, ml=${config.mlServiceUrl})`
    );
  }
);

const shutdown = () => {
  server.close(() => {
    repo.close();
    process.exit(0);
  });
};

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
