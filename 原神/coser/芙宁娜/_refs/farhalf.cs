using System;
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Drawing2D;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;

public static class FarHalf3
{
    public static void Run(string farPath, string bodyPath, string hallPath, string dstPath)
    {
        int halfH = 200;
        int feetY = 648;

        using (var bodySrc = new Bitmap(bodyPath))
        using (var cut = Cut(bodySrc))
        using (var hallSrc = new Bitmap(hallPath))
        using (var hall = new Bitmap(hallSrc.Width, hallSrc.Height, PixelFormat.Format24bppRgb))
        {
            using (var g = Graphics.FromImage(hall))
            {
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.DrawImage(hallSrc, 0, 0, hall.Width, hall.Height);
            }

            Rectangle box = OpaqueBox(cut);
            float scale = halfH / (float)box.Height;
            int dw = Math.Max(1, (int)Math.Round(box.Width * scale));
            int dh = halfH;
            int dx = (hall.Width - dw) / 2;
            int dy = feetY - dh;

            using (var g = Graphics.FromImage(hall))
            {
                g.InterpolationMode = InterpolationMode.HighQualityBicubic;
                g.PixelOffsetMode = PixelOffsetMode.HighQuality;
                using (var shadow = new SolidBrush(Color.FromArgb(70, 0, 0, 0)))
                {
                    int sw = (int)(dw * 0.28);
                    int sh = Math.Max(6, dh / 28);
                    int sx = hall.Width / 2 - sw / 2;
                    int sy = dy + dh - sh / 2;
                    g.FillEllipse(shadow, sx, sy, sw, sh);
                }
                g.DrawImage(cut, new Rectangle(dx, dy, dw, dh), box, GraphicsUnit.Pixel);
            }

            SaveJpeg(hall, dstPath);
            Console.WriteLine("halfH=" + halfH + " feetY=" + feetY + " placed=" + dx + "," + dy + " " + dw + "x" + dh);
        }
    }

    static void Measure(string path, out int top, out int bottom)
    {
        using (var bmp = new Bitmap(path))
        {
            int w = bmp.Width;
            int h = bmp.Height;
            int x0 = (int)(w * 0.38);
            int x1 = (int)(w * 0.62);
            top = h;
            bottom = 0;
            for (int y = 0; y < h; y++)
            {
                for (int x = x0; x < x1; x++)
                {
                    Color c = bmp.GetPixel(x, y);
                    bool figure = (c.B > c.R + 18 && c.B > 90) || (c.R > 200 && c.G > 200 && c.B > 205 && y > h / 8);
                    if (!figure) continue;
                    if (y < top) top = y;
                    if (y > bottom) bottom = y;
                }
            }
            if (bottom <= top)
            {
                top = h / 5;
                bottom = (int)(h * 0.78);
            }
        }
    }

    static Bitmap Cut(Bitmap srcBmp)
    {
        var bmp = new Bitmap(srcBmp.Width, srcBmp.Height, PixelFormat.Format32bppArgb);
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
        return bmp;
    }

    static bool Dark(byte[] buf, int stride, int x, int y, int max)
    {
        int i = y * stride + x * 4;
        int b = buf[i];
        int g = buf[i + 1];
        int r = buf[i + 2];
        int m = r;
        if (g > m) m = g;
        if (b > m) m = b;
        return m < max;
    }

    static Rectangle OpaqueBox(Bitmap bmp)
    {
        int w = bmp.Width;
        int h = bmp.Height;
        int minX = w, minY = h, maxX = 0, maxY = 0;
        for (int y = 0; y < h; y++)
        {
            for (int x = 0; x < w; x++)
            {
                if (bmp.GetPixel(x, y).A < 16) continue;
                if (x < minX) minX = x;
                if (y < minY) minY = y;
                if (x > maxX) maxX = x;
                if (y > maxY) maxY = y;
            }
        }
        return Rectangle.FromLTRB(minX, minY, maxX + 1, maxY + 1);
    }

    static void SaveJpeg(Bitmap bmp, string path)
    {
        var codec = ImageCodecInfo.GetImageEncoders()[0];
        foreach (var c in ImageCodecInfo.GetImageEncoders())
        {
            if (c.MimeType == "image/jpeg") codec = c;
        }
        var p = new EncoderParameters(1);
        p.Param[0] = new EncoderParameter(Encoder.Quality, 92L);
        bmp.Save(path, codec, p);
    }
}
