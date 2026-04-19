-- Create feedback table for storing user ratings and corrections from research agent
CREATE TABLE public.feedback (
  id UUID NOT NULL DEFAULT gen_random_uuid() PRIMARY KEY,
  run_id TEXT NOT NULL,
  query TEXT NOT NULL,
  rating INTEGER CHECK (rating >= 1 AND rating <= 5),
  correction TEXT,
  query_type TEXT,
  response_style TEXT,
  tools_used TEXT[],
  metadata JSONB DEFAULT '{}'::jsonb,
  created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now()
);

-- Index for faster lookups by run_id
CREATE INDEX idx_feedback_run_id ON public.feedback(run_id);
CREATE INDEX idx_feedback_created_at ON public.feedback(created_at DESC);

-- Enable RLS
ALTER TABLE public.feedback ENABLE ROW LEVEL SECURITY;

-- Service role (your Python backend) bypasses RLS automatically using SUPABASE_SERVICE_KEY.
-- For safety, allow public read so you can build a dashboard later if needed.
CREATE POLICY "Anyone can read feedback"
ON public.feedback
FOR SELECT
USING (true);

-- Block anonymous writes — only service role key can insert/update/delete
CREATE POLICY "No anonymous inserts"
ON public.feedback
FOR INSERT
TO anon, authenticated
WITH CHECK (false);