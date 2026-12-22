import unittest

from forge_runtime import Application, Provider


class ProviderLifecycleTest(unittest.TestCase):
    def test_all_providers_register_before_boot(self):
        events = []

        class Consumer(Provider):
            def boot(self):
                events.append(self.app.make("greeting"))

        class Greeting(Provider):
            def register(self):
                self.app.bind("greeting", "hello")
                events.append("registered")

        app = Application(providers=[Consumer, Greeting])
        self.assertEqual(events, ["registered", "hello"])
        self.assertEqual(app.make("greeting"), "hello")
