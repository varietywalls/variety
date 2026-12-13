#!/usr/bin/python3
# -*- Mode: Python; coding: utf-8; indent-tabs-mode: nil; tab-width: 4 -*-
### BEGIN LICENSE
# Copyright (c) 2012, Peter Levi <peterlevi@peterlevi.com>
# This program is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License version 3, as published
# by the Free Software Foundation.
#
# This program is distributed in the hope that it will be useful, but
# WITHOUT ANY WARRANTY; without even the implied warranties of
# MERCHANTABILITY, SATISFACTORY QUALITY, or FITNESS FOR A PARTICULAR
# PURPOSE.  See the GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with this program.  If not, see <http://www.gnu.org/licenses/>.
### END LICENSE
import os
import os.path
import shutil
import tempfile
import unittest
from unittest import mock

from variety import Util
from variety.ImageFetcher import ImageFetcher


class TestImageFetcher(unittest.TestCase):
    @unittest.skipIf(os.getenv("SKIP_DOWNLOADER_TESTS"), "Skipping downloader tests (SKIP_DOWNLOADER_TESTS is set)")
    def test_fetch(self):
        target_folder = "/tmp/variety/ImageFetcher"
        shutil.rmtree(target_folder, ignore_errors=True)
        os.makedirs(target_folder)
        for url in [
            "https://w.wallhaven.cc/full/dg/wallhaven-dgeqoj.jpg",
            "http://unsplash.com/photos/7EqQ1s3wIAI/download",
        ]:
            f = ImageFetcher.fetch(url, target_folder, verbose=False)
            self.assertIsNotNone(f)
            self.assertTrue(os.path.isfile(f))
            self.assertTrue(Util.is_image(f, check_contents=False))
            self.assertTrue(Util.is_image(f, check_contents=True))
            self.assertNotEqual("download", f)

    def test_extract_from_cd(self):
        self.assertEqual(
            "img.jpg",
            ImageFetcher.extract_filename_from_content_disposition("attachment; filename=img.jpg"),
        )
        self.assertEqual(
            "img.jpg",
            ImageFetcher.extract_filename_from_content_disposition(
                "attachment; filename='img.jpg'"
            ),
        )
        self.assertEqual(
            "img.jpg",
            ImageFetcher.extract_filename_from_content_disposition(
                'attachment; filename="img.jpg"'
            ),
        )
        self.assertEqual(
            None, ImageFetcher.extract_filename_from_content_disposition("attachment; a=b")
        )

    def test_fetch_ignores_paths_in_content_disposition(self):
        from PIL import Image

        with tempfile.TemporaryDirectory() as tmp:
            target_folder = os.path.join(tmp, "fetched")
            os.makedirs(target_folder)
            img_path = os.path.join(tmp, "src.png")
            Image.new("RGB", (500, 500)).save(img_path)
            with open(img_path, "rb") as f:
                img_bytes = f.read()

            for cd in [
                'attachment; filename="../escaped.png"',
                'attachment; filename="%s/abs.png"' % tmp,
                "attachment; filename=..",
            ]:
                response = mock.Mock(
                    url="https://example.com/x/pic.png",
                    headers={"content-type": "image/png", "content-disposition": cd},
                )
                response.iter_content.return_value = [img_bytes]
                with mock.patch(
                    "variety.ImageFetcher.Util.request", return_value=response
                ), mock.patch("variety.ImageFetcher.Util.write_metadata"):
                    f = ImageFetcher.fetch(
                        "https://example.com/x/pic.png", target_folder, verbose=False
                    )
                self.assertIsNotNone(f, cd)
                self.assertEqual(target_folder, os.path.dirname(f), cd)
            self.assertEqual(["fetched", "src.png"], sorted(os.listdir(tmp)))

    def test_url_ok(self):
        self.assertFalse(ImageFetcher.url_ok("some garbage", False, ["flickr.com", "wallbase.cc"]))
        self.assertFalse(ImageFetcher.url_ok("some garbage", True, ["flickr.com", "wallbase.cc"]))
        self.assertFalse(ImageFetcher.url_ok("http://www.host.com/x/y/z", False, ["flickr.com"]))
        self.assertFalse(
            ImageFetcher.url_ok("http://cnn.com/x/y", True, ["flickr.com", "wallbase.cc"])
        )
        self.assertFalse(
            ImageFetcher.url_ok("http://somehost.com/x/y", True, ["", "flickr.com", "wallbase.cc"])
        )
        self.assertTrue(ImageFetcher.url_ok("http://www.host.com/x/y/z.jpg", False, ["flickr.com"]))
        self.assertTrue(
            ImageFetcher.url_ok("http://www.wallbase.cc/x/y/z", True, ["flickr.com", "wallbase.cc"])
        )
        self.assertTrue(
            ImageFetcher.url_ok("https://www.flickr.com/a", True, ["flickr.com", "wallbase.cc"])
        )


if __name__ == "__main__":
    unittest.main()
