using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public static class Cutout3
{
    public static void Run(string src, string dst)
    {
        using (var srcBmp = new Bitmap(src))
        using (var bmp = new Bitmap(srcBmp.Width, srcBmp.Height, PixelFormat.Format32bppArgb))
        {
            using (var g = Graphics.FromImage(bmp))
            {
                g.DrawImage(srcBmp, 0, 0, srcBmp.Width, srcBmp.Height);
            }

            int w = bmp.Width;
            int h = bmp.Height;
            var rect = new Rectangle(0, 0, w, h);
            var data = bmp.LockBits(rect, ImageLockMode.ReadWrite, PixelFormat.Format32bppArgb);
            int stride = data.Stride;
            byte[] buf = new byte[stride * h];
            Marshal.Copy(data.Scan0, buf, 0, buf.Length);

            bool[] bg = new bool[w * h];
            var q = new Queue<int>();
            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    if (x != 0 && y != 0 && x != w - 1 && y != h - 1) continue;
                    if (!Dark(buf, stride, x, y, 28)) continue;
                    int id = y * w + x;
                    bg[id] = true;
                    q.Enqueue(id);
                }
            }

            int[] dx = { 1, -1, 0, 0, 1, 1, -1, -1 };
            int[] dy = { 0, 0, 1, -1, 1, -1, 1, -1 };
            while (q.Count > 0)
            {
                int id = q.Dequeue();
                int x = id % w;
                int y = id / w;
                for (int k = 0; k < 8; k++)
                {
                    int nx = x + dx[k];
                    int ny = y + dy[k];
                    if (nx < 0 || ny < 0 || nx >= w || ny >= h) continue;
                    int nid = ny * w + nx;
                    if (bg[nid]) continue;
                    if (!Dark(buf, stride, nx, ny, 28)) continue;
                    bg[nid] = true;
                    q.Enqueue(nid);
                }
            }

            for (int y = 0; y < h; y++)
            {
                for (int x = 0; x < w; x++)
                {
                    int id = y * w + x;
                    int i = y * stride + x * 4;
                    bool clear = bg[id];
                    if (!clear)
                    {
                        bool edge = (x > 0 && bg[id - 1]) || (x + 1 < w && bg[id + 1]) || (y > 0 && bg[id - w]) || (y + 1 < h && bg[id + w]);
                        if (edge && Dark(buf, stride, x, y, 42)) clear = true;
                    }
                    buf[i + 3] = clear ? (byte)0 : (byte)255;
                }
            }

            Marshal.Copy(buf, 0, data.Scan0, buf.Length);
            bmp.UnlockBits(data);
            bmp.Save(dst, ImageFormat.Png);
        }
    }

    static bool Dark(byte[] buf, int stride, int x, int y, int limit)
    {
        int i = y * stride + x * 4;
        int b = buf[i];
        int g = buf[i + 1];
        int r = buf[i + 2];
        int m = r > g ? r : g;
        if (b > m) m = b;
        return m < limit;
    }
}
