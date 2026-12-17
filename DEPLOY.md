# Deploying the timer

## Configure Supabase

1. Create a Supabase project.
2. In the project's Realtime settings, leave public channel access enabled. The timer uses public Broadcast channels and does not need a database table.
3. Copy the Project URL and the publishable key from the project's Connect dialog.
4. Put them in `supabase-config.js`:

   ```js
   window.TIMER_SUPABASE_CONFIG = {
     url: 'https://your-project.supabase.co',
     publishableKey: 'sb_publishable_...'
   };
   ```

Use only the publishable key in this browser app. Never put a secret or service-role key in `supabase-config.js`.

## Deploy to Vercel

Deploy the project folder to Vercel as a static site. No build command or database migration is needed. `vercel.json` sends the site root to `Timer.html`.

Open the deployed site on the laptop. It creates a private room link; copy that link to the phone and open it in a browser. The devices can be on different networks. Keep the laptop timer page open while using the remote.

The laptop starts with 6 groups each time the page is opened. Scores can be entered directly on the laptop or phone, or adjusted with the plus/minus buttons. On the laptop, choose the group taking the drawing turn in the panel to the left of the timer; the ranking appears on the right. From the phone, adjust the timer, choose and apply a custom group count from 2–12 for the current session, and scroll vertically to reach the controls. Reducing the count removes the last groups and their scores after confirmation. Anyone with the room link can control that room, so share it only with trusted people.
