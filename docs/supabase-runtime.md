# Supabase Runtime Persistence

Day 0.5 can use Supabase for durable backend persistence.

Required backend-only environment variables:

```env
TWOSOURCE_SUPABASE_URL=https://your-project-ref.supabase.co
TWOSOURCE_SUPABASE_SERVICE_ROLE_KEY=your-service-role-key
```

Security rules:

- Keep the service role key only in `backend/.env`.
- Never put the service role key in `frontend/.env.local`.
- Never prefix the service role key with `NEXT_PUBLIC_`.
- Rotate the service role key immediately if it is exposed in chat, logs, screenshots, or commits.

Repository mode:

- If both Supabase variables are present, the backend uses `SupabaseRepository`.
- If either is missing, the backend falls back to `InMemoryRepository`.
