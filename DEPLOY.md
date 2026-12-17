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

Deploy the project folder to Vercel as a static site. No build command or database migration is needed. The site root opens the game selection page; choose **TIME CHALLENGE!** to open `Timer.html`, or **Remote PPT** to open `PPT.html`.

Open the deployed site on the laptop and choose **TIME CHALLENGE!**. It creates a private room link; copy that link to the phone and open it in a browser. The devices can be on different networks. Keep the laptop timer page open while using the remote.

## Remote PPT

The desktop PowerPoint remote works with `.ppt` and `.pptx` files on Windows. It requires Microsoft PowerPoint desktop and Python 3.10 or newer on the laptop.

1. Deploy the site and configure Supabase as described above.
2. Open **Remote PPT** from the site homepage. Download `start_remote_ppt.bat`, `RemotePPTHost.py`, `requirements-remote-ppt.txt`, and `supabase-config.js` into the same folder on the laptop.
3. Run `start_remote_ppt.bat`. It installs the Python dependencies if needed, asks for the deployed HTTPS site URL, and opens a file picker for the presentation.
4. PowerPoint opens the selected presentation as a slideshow. The helper prints and copies a private remote link; open it on the phone. Keep the helper running while presenting.

The helper only accepts previous/next/first/last slide commands. It uses the publishable Supabase key from `supabase-config.js`; never put a secret or service-role key in that file. Share the generated room link only with trusted people. The previous browser-PDF mode remains available at `PPTPDF.html`.

The laptop starts with 6 groups each time the page is opened. Scores can be entered directly on the laptop or phone, or adjusted with the plus/minus buttons. The laptop displays the drawing-turn group to the left of the timer and the ranking on the right. Choose the drawing-turn group from the phone remote. From the phone, adjust the timer, choose and apply a custom group count from 2–12 for the current session, and scroll vertically to reach the controls. Reducing the count removes the last groups and their scores after confirmation. Anyone with the room link can control that room, so share it only with trusted people.
